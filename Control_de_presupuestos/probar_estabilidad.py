"""Regresiones de estabilidad: todas usan una copia temporal de sefel.db."""
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor

import respaldos
import cambiar_clave
from sefel import database as db, cotizaciones, identificadores, migracion_guiada, proyecto_guiado
from sefel import cliente_api, validaciones
from sefel.bloqueo_archivos import bloquear
from servidor import seguridad


class BaseTemporal(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.dir = Path(temporal.name)
        self.base = self.dir / "servidor.db"
        shutil.copy2(Path(__file__).with_name("sefel.db"), self.base)
        entorno = patch.dict(os.environ, {"SEFEL_DB_PATH": str(self.base)})
        entorno.start()
        self.addCleanup(entorno.stop)
        parche = patch.multiple(respaldos, BASE_DIR=self.dir, BASE_DATOS=self.base,
                                CARPETA_RESPALDOS=self.dir / "copias")
        parche.start()
        self.addCleanup(parche.stop)
        cotizaciones.crear_tablas_cotizaciones()
        migracion_guiada.preparar_categorias()
        identificadores.preparar_codigos()
        seguridad.preparar()
        from servidor.mantenimiento import preparar_mantenimiento
        preparar_mantenimiento()
        salt, hash_clave = db.generar_hash_contrasena("Clave temporal segura")
        with db.obtener_conexion() as c:
            c.execute("INSERT INTO usuarios(usuario,password_hash,salt,rol) VALUES (?,?,?,?)",
                      ("prueba", hash_clave, salt, "gerencia"))

    def huella(self):
        return hashlib.sha256(self.base.read_bytes()).hexdigest()

    def cantidad_obras(self):
        with db.obtener_conexion() as c:
            return c.execute("SELECT COUNT(*) FROM obras").fetchone()[0]


class Respaldos(BaseTemporal):
    def test_copia_independiente(self):
        antes = self.cantidad_obras()
        copia = respaldos.crear_respaldo()
        db.agregar_obra("Posterior", "")
        with closing(sqlite3.connect(copia)) as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM obras").fetchone()[0], antes)
        self.assertTrue(respaldos.verificar_integridad(copia))

    def test_restaurar_y_conservar_copia_previa(self):
        sesion, estado = seguridad.ingresar("prueba", "Clave temporal segura", "pc-prueba")
        self.assertEqual(estado, 200)
        antes = self.cantidad_obras()
        copia = respaldos.crear_respaldo()
        db.agregar_obra("Posterior", "")
        seguridad.ingresar("inexistente", "mal", "otro")
        previo = respaldos.recuperar_base(copia)
        self.assertEqual(self.cantidad_obras(), antes)
        self.assertTrue(previo.is_file())
        with closing(sqlite3.connect(previo)) as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM obras").fetchone()[0], antes + 1)
        self.assertIsNone(seguridad.identidad(sesion["token"]))
        with db.obtener_conexion() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM intentos_api").fetchone()[0], 0)
        self.assertTrue(respaldos.verificar_integridad(self.base))
        self.assertFalse(list(self.dir.glob(".restauracion-*")))

    def test_restauracion_con_archivo_antiguo_remanente(self):
        copia = respaldos.crear_respaldo()
        anterior = self.dir / "restauracion_temporal.db"
        anterior.write_bytes(b"archivo de una version anterior")
        respaldos.recuperar_base(copia)
        self.assertTrue(anterior.exists())
        self.assertTrue(respaldos.verificar_integridad(self.base))

    def test_archivo_invalido_no_modifica_base(self):
        malo = self.dir / "malo.db"
        malo.write_bytes(b"corrupto")
        huella = self.huella()
        with self.assertRaises(RuntimeError):
            respaldos.recuperar_base(malo)
        self.assertEqual(self.huella(), huella)

    def test_esquema_incorrecto_se_rechaza(self):
        falso = self.dir / "falso.db"
        with closing(sqlite3.connect(falso)) as c, c:
            for tabla in respaldos.TABLAS_REQUERIDAS:
                c.execute(f"CREATE TABLE {tabla}(id INTEGER)")
        self.assertFalse(respaldos.verificar_integridad(falso))

    def test_error_reemplazo_original_intacto(self):
        copia = respaldos.crear_respaldo()
        db.agregar_obra("Conservar", "")
        original = respaldos.os.replace
        huella = self.huella()
        def reemplazar(origen, destino):
            if Path(destino) == self.base:
                raise PermissionError("Simulación de archivo en uso")
            return original(origen, destino)
        with patch.object(respaldos.os, "replace", side_effect=reemplazar):
            with self.assertRaises(PermissionError):
                respaldos.recuperar_base(copia)
        self.assertEqual(self.huella(), huella)
        self.assertFalse(list(self.dir.glob(".restauracion-*")))
        self.assertGreaterEqual(len(list(respaldos.CARPETA_RESPALDOS.glob("*.db"))), 2)

    def test_error_copia_no_publica_incompleto(self):
        def fallo(origen, destino):
            destino.write_bytes(b"parcial")
            raise sqlite3.OperationalError("simulado")
        with patch.object(respaldos, "copiar_base", side_effect=fallo):
            with self.assertRaises(sqlite3.OperationalError):
                respaldos.crear_respaldo()
        self.assertFalse(list(respaldos.CARPETA_RESPALDOS.iterdir()))

    def test_servicio_activo_bloquea_restauracion(self):
        copia = respaldos.crear_respaldo()
        antes = self.huella()
        # Otro proceso realmente mantiene el bloqueo, igual que un microservicio.
        codigo = ("from sefel.bloqueo_archivos import bloquear; import sys\n"
                  "with bloquear(sys.argv[1], 'gestion'):\n"
                  " print('ACTIVO', flush=True); sys.stdin.readline()\n")
        p = subprocess.Popen([sys.executable, "-c", codigo, str(self.dir)],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(p.stdout.readline().strip(), "ACTIVO")
            with self.assertRaises(RuntimeError):
                respaldos.recuperar_base(copia)
            self.assertEqual(self.huella(), antes)
        finally:
            p.communicate("\n", timeout=10)
        respaldos.recuperar_base(copia)

    def test_archivos_transacciones_no_se_borran(self):
        copia = respaldos.crear_respaldo()
        auxiliar = Path(str(self.base) + "-wal")
        auxiliar.write_bytes(b"simulacion de transaccion")
        try:
            with self.assertRaises(RuntimeError):
                respaldos.recuperar_base(copia)
            self.assertTrue(auxiliar.exists())
        finally:
            auxiliar.unlink()

    def test_recuperar_base_danada(self):
        copia = respaldos.crear_respaldo()
        self.base.write_bytes("original dañado".encode())
        previo = respaldos.recuperar_base(copia)
        self.assertEqual(previo.read_bytes(), "original dañado".encode())
        self.assertTrue(respaldos.verificar_integridad(self.base))


class Consistencia(BaseTemporal):
    def test_conexion_cierra_y_revierte(self):
        antes = self.cantidad_obras()
        with self.assertRaises(RuntimeError):
            with db.obtener_conexion() as c:
                c.execute("INSERT INTO obras(nombre,descripcion) VALUES ('incompleta','')")
                raise RuntimeError("simulación")
        with self.assertRaises(sqlite3.ProgrammingError):
            c.execute("SELECT 1")
        self.assertEqual(self.cantidad_obras(), antes)

    def test_codigo_no_puede_cambiarse_por_api(self):
        db.agregar_recurso("AUTOMATICO", "Prueba código", "Material", "kg", 100)
        with db.obtener_conexion() as c:
            fila = c.execute("SELECT id,codigo,codigo_registro FROM recursos WHERE nombre='Prueba código'").fetchone()
        self.assertTrue(db.actualizar_recurso(fila[0], "MANIPULADO", "Editado", "Material", "kg", 200))
        with db.obtener_conexion() as c:
            self.assertEqual(c.execute("SELECT id,codigo,codigo_registro FROM recursos WHERE nombre='Editado'").fetchone(), fila)

    def test_sesion_concurrente_unica(self):
        with ThreadPoolExecutor(max_workers=2) as grupo:
            resultados = list(grupo.map(lambda n: seguridad.ingresar("prueba", "Clave temporal segura", f"pc{n}")[1], (1,2)))
        self.assertEqual(sorted(resultados), [200,409])

    def test_rotacion_de_clave_revoca_sesion(self):
        sesion, _ = seguridad.ingresar("prueba", "Clave temporal segura", "pc1")
        cambiar_clave.cambiar_clave("prueba", "Nueva clave temporal")
        self.assertIsNone(seguridad.identidad(sesion["token"]))
        self.assertEqual(seguridad.ingresar("prueba", "Clave temporal segura", "pc1")[1], 401)
        self.assertEqual(seguridad.ingresar("prueba", "Nueva clave temporal", "pc1")[1], 200)

    def test_sesion_expirada_no_revive(self):
        with patch.object(seguridad.time, "time", return_value=1000):
            sesion, _ = seguridad.ingresar("prueba", "Clave temporal segura", "pc1")
        with patch.object(seguridad.time, "time", return_value=1120):
            self.assertIsNone(seguridad.identidad(sesion["token"]))
            self.assertEqual(seguridad.ingresar("prueba", "Clave temporal segura", "pc2")[1], 200)

    def test_validacion_campos_explica_causa(self):
        with self.assertRaisesRegex(validaciones.ErrorValidacion, "obligatorio"):
            validaciones.texto("   ", "Nombre de obra")
        with self.assertRaisesRegex(validaciones.ErrorValidacion, "máximo"):
            validaciones.texto("x"*151, "Nombre de obra")
        with self.assertRaises(validaciones.ErrorValidacion):
            validaciones.argumentos(cotizaciones.cambiar_estado_cotizacion, [1, []], {})
        with self.assertRaises(validaciones.ErrorValidacion):
            validaciones.argumentos(db.agregar_gasto, [None, "Partida", "Concepto", 1, "01-01-2026"], {})

    def test_aprobacion_repetida_no_duplica_presupuesto(self):
        datos = dict(obra="Obra prueba", cliente="Cliente", gg=12, utilidad=15,
                     partidas=[dict(nombre="Partida", unidad="m2", cantidad=2,
                                    recursos=[dict(nombre="Recurso", categoria="Material",
                                                   unidad="kg", precio=100, cantidad=3)])])
        r = proyecto_guiado.crear_proyecto_guiado(datos)
        cotizaciones.cambiar_estado_cotizacion(r["cotizacion"], "Emitido")
        cotizaciones.cambiar_estado_cotizacion(r["cotizacion"], "Aprobado", r["obra"])
        with self.assertRaises(ValueError):
            cotizaciones.cambiar_estado_cotizacion(r["cotizacion"], "Aprobado", r["obra"])
        self.assertEqual(db.obtener_total_presupuesto_obra(r["obra"]), 600)


class ContadorAcceso(BaseTemporal):
    def test_contador_progresivo_y_bloqueo(self):
        with patch.object(seguridad.time, "time", return_value=1000):
            for n in (1, 2, 3):
                datos, estado = seguridad.ingresar("prueba", "incorrecta", "pc")
                self.assertEqual(estado, 429 if n == 3 else 401)
                self.assertEqual(datos["intentos"], n)
                self.assertEqual(datos["max_intentos"], 3)
                self.assertEqual(datos["intentos_restantes"], 3 - n)
                self.assertIn(f"Intento {n} de 3", datos["error"])
                self.assertEqual(datos["segundos_bloqueo"], 60 if n == 3 else 0)
        with patch.object(seguridad.time, "time", return_value=1059):
            datos, estado = seguridad.ingresar("prueba", "Clave temporal segura", "pc")
            self.assertEqual(estado, 429)
            self.assertEqual(datos["intentos"], 3)
            self.assertEqual(datos["segundos_bloqueo"], 1)
        with patch.object(seguridad.time, "time", return_value=1060):
            datos, estado = seguridad.ingresar("prueba", "incorrecta", "pc")
            self.assertEqual(estado, 401)
            self.assertEqual(datos["intentos"], 1)

    def test_contador_persistente_al_cambiar_usuario(self):
        datos, _ = seguridad.ingresar("inexistente1", "mal", "pc")
        self.assertEqual(datos["intentos"], 1)
        seguridad.preparar()  # Reinicio del servicio con la misma base.
        datos, _ = seguridad.ingresar("inexistente2", "mal", "pc")
        self.assertEqual(datos["intentos"], 2)
        datos, estado = seguridad.ingresar("inexistente3", "mal", "pc")
        self.assertEqual(estado, 429)
        self.assertEqual(datos["intentos"], 3)

    def test_contador_cuenta_desde_otro_origen(self):
        datos, _ = seguridad.ingresar("prueba", "mal", "pc1")
        self.assertEqual(datos["intentos"], 1)
        datos, _ = seguridad.ingresar("prueba", "mal", "pc2")
        self.assertEqual(datos["intentos"], 2)
        datos, estado = seguridad.ingresar("prueba", "mal", "pc3")
        self.assertEqual(estado, 429)
        self.assertEqual(datos["intentos"], 3)

    def test_login_correcto_reinicia_contador(self):
        seguridad.ingresar("prueba", "mal", "pc")
        datos, estado = seguridad.ingresar("prueba", "Clave temporal segura", "pc")
        self.assertEqual(estado, 200)
        seguridad.salir(datos["token"])
        datos, estado = seguridad.ingresar("prueba", "mal", "pc")
        self.assertEqual(estado, 401)
        self.assertEqual(datos["intentos"], 1)


class Cliente(unittest.TestCase):
    def test_recibe_contador_y_tiempo_desde_servidor(self):
        from urllib.error import HTTPError
        from io import BytesIO
        import json
        datos = seguridad.respuesta_intentos(3, 60)
        fallo = HTTPError("http://localhost", 429, "Too Many Requests", {},
                          BytesIO(json.dumps(datos).encode()))
        with patch.object(cliente_api, "urlopen", side_effect=fallo):
            with self.assertRaises(cliente_api.ErrorAPI) as captura:
                cliente_api.login("prueba", "mal")
        self.assertEqual(captura.exception.estado, 429)
        self.assertEqual(captura.exception.detalles["intentos"], 3)
        self.assertEqual(captura.exception.detalles["segundos_bloqueo"], 60)
        self.assertIn("Intento 3 de 3", str(captura.exception))

    def test_error_red_escritura_no_reintenta(self):
        from urllib.error import URLError
        with patch.object(cliente_api, "urlopen", side_effect=URLError("simulado")) as apertura:
            with self.assertRaisesRegex(cliente_api.ErrorAPI, "antes de volver a guardarlo"):
                cliente_api.agregar_obra("Obra", "")
            self.assertEqual(apertura.call_count, 1)

    def test_nan_rechazado_antes_de_http(self):
        with patch.object(cliente_api, "urlopen") as apertura:
            with self.assertRaises(cliente_api.ErrorAPI):
                cliente_api.agregar_recurso("AUTO", "Recurso", "Material", "kg", float("nan"))
            apertura.assert_not_called()

    def test_error_sesion_diferenciado(self):
        from urllib.error import HTTPError
        from io import BytesIO
        error = HTTPError("http://localhost", 401, "Unauthorized", {}, BytesIO(b'{"error":"Sesion invalida"}'))
        with patch.object(cliente_api, "urlopen", side_effect=error):
            with self.assertRaises(cliente_api.ErrorAPI) as captura:
                cliente_api.solicitud(8002, "revision", {})
            self.assertEqual(captura.exception.estado, 401)


class InterfazContador(unittest.TestCase):
    """Comprueba el texto y el temporizador sin abrir una ventana gráfica."""
    def test_muestra_intentos_y_cuenta_regresiva(self):
        from unittest.mock import MagicMock
        from sefel.login import LoginView
        vista = LoginView.__new__(LoginView)
        vista.ventana = MagicMock()
        vista.entrada_usuario = MagicMock()
        vista.entrada_usuario.get.return_value = "prueba"
        vista.entrada_contrasena = MagicMock()
        vista.entrada_contrasena.get.return_value = "mal"
        vista.label_mensaje = MagicMock()
        vista.boton_ingresar = MagicMock()
        vista.bloqueado = False
        vista._temporizador = None
        for n in (1, 2, 3):
            segundos = 60 if n == 3 else 0
            datos = seguridad.respuesta_intentos(n, segundos)
            error = cliente_api.ErrorAPI(datos["error"], 429 if n == 3 else 401, datos)
            with patch.object(cliente_api, "login", side_effect=error), patch("time.monotonic", return_value=1000):
                vista.iniciar_sesion()
            texto = vista.label_mensaje.config.call_args.kwargs["text"]
            self.assertIn(f"Intento {n} de 3", texto)
            if n < 3:
                self.assertIn("intento", texto)
                self.assertFalse(vista.bloqueado)
            else:
                self.assertIn("60 segundos", texto)
                self.assertTrue(vista.bloqueado)
                vista.boton_ingresar.config.assert_called_with(state="disabled")
        # Ejecutar el mismo callback al cumplirse el plazo.
        callback = vista.ventana.after.call_args.args[1]
        with patch("time.monotonic", return_value=1060):
            callback()
        self.assertFalse(vista.bloqueado)
        vista.boton_ingresar.config.assert_called_with(state="normal")
        vista.label_mensaje.config.assert_called_with(text="Puede volver a intentar.")


class ArchivosPDF(unittest.TestCase):
    def test_exportacion_fallida_conserva_archivo(self):
        from sefel.archivo_pdf import pdf_seguro
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "reporte.pdf"
            original = b"original"
            ruta.write_bytes(original)
            @pdf_seguro
            def incompleto(ruta):
                Path(ruta).write_bytes(b"%PDF- parcial")
            with self.assertRaises(ValueError):
                incompleto(ruta)
            self.assertEqual(ruta.read_bytes(), original)
            self.assertEqual(list(Path(carpeta).iterdir()), [ruta])

    def test_exportacion_real_reporte(self):
        from sefel.reportes import generar_reporte
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "reporte.pdf"
            generar_reporte(str(ruta), "Prueba", ["Recurso", "Precio"], [["Cemento", "$7.500"]], [250,100])
            self.assertTrue(ruta.read_bytes().startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
