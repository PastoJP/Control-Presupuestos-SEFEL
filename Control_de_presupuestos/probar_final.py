"""Pruebas nuevas sobre copias temporales: acceso, autorización, respaldo y Excel."""
import os
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from openpyxl import load_workbook
from probar_estabilidad import BaseTemporal
from probar_api import API
from servidor import seguridad, mantenimiento
from sefel import database as db, cliente_api as api
from sefel.reportes_excel import crear_libro, reporte_presupuesto_detallado
import respaldos

class SeguridadFinal(BaseTemporal):
    def setUp(self):
        super().setUp()
        with db.obtener_conexion() as c:
            c.execute("UPDATE usuarios SET rol='administrador' WHERE usuario='prueba'")
    def entrar(self):
        datos,estado=seguridad.ingresar("prueba","Clave temporal segura","local")
        self.assertEqual(estado,200)
        self.assertNotIn("ticket",datos)
        return datos["token"]
    def test_admin_acceso_directo_sin_codigo(self):
        token=self.entrar()
        self.assertEqual(seguridad.identidad(token),"administrador")
    def test_admin_sesion_unica_multiequipo(self):
        token=self.entrar()
        self.assertEqual(seguridad.ingresar("prueba","Clave temporal segura","pc2")[1],409)
        seguridad.salir(token)
        self.assertEqual(seguridad.ingresar("prueba","Clave temporal segura","pc2")[1],200)
    def test_migracion_clave_sin_forzar_cambio(self):
        with db.obtener_conexion() as c:
            antes=c.execute("SELECT password_hash,salt FROM usuarios WHERE usuario='prueba'").fetchone()
            c.execute("UPDATE usuarios SET debe_cambiar=1,solo_local=1 WHERE usuario='prueba'")
            c.execute("DELETE FROM seguridad_migraciones WHERE nombre='clave_estable_312'")
        seguridad.preparar()
        with db.obtener_conexion() as c:
            despues=c.execute("SELECT password_hash,salt,debe_cambiar,solo_local FROM usuarios WHERE usuario='prueba'").fetchone()
        self.assertEqual(despues,(*antes,0,0))
        datos,estado=seguridad.ingresar("prueba","Clave temporal segura","pc2")
        self.assertEqual(estado,200)
        self.assertNotIn("ticket",datos)
        seguridad.salir(datos["token"])
        self.assertEqual(seguridad.ingresar("prueba","Clave temporal segura","pc2")[1],200)

    def test_clave_demo_se_conserva_solo_local(self):
        # Una clave de demostración no obliga a sustituirla para probar
        # localmente, pero tampoco queda habilitada para la red.
        datos,estado=seguridad.ingresar("admin","123","127.0.0.1")
        self.assertEqual(estado,200)
        self.assertNotIn("ticket",datos)
        seguridad.salir(datos["token"])
        self.assertEqual(seguridad.ingresar("admin","123","192.168.1.2")[1],403)
        self.assertEqual(seguridad.ingresar("admin","123","127.0.0.1")[1],200)

    def test_admin_tres_fallos_bloqueo(self):
        with patch.object(seguridad.time,"time",return_value=3000):
            for n in range(1,4):
                datos,estado=seguridad.ingresar("prueba","mal","local")
                self.assertEqual(datos["intentos"],n)
                self.assertEqual(estado,429 if n==3 else 401)
            self.assertEqual(datos["segundos_bloqueo"],60)
        with patch.object(seguridad.time,"time",return_value=3059):
            self.assertEqual(seguridad.ingresar("prueba","Clave temporal segura","pc2")[1],429)
        with patch.object(seguridad.time,"time",return_value=3060):
            self.assertEqual(seguridad.ingresar("prueba","Clave temporal segura","pc2")[1],200)
    def test_migracion_version_anterior_no_bloquea_admin(self):
        token=self.entrar()
        with db.obtener_conexion() as c:
            c.execute("ALTER TABLE usuarios ADD COLUMN mfa_secreto TEXT")
            c.execute("ALTER TABLE usuarios ADD COLUMN mfa_ultimo INTEGER DEFAULT -1")
            c.execute("UPDATE usuarios SET mfa_secreto='antiguo',mfa_ultimo=42,solo_local=1 WHERE usuario='prueba'")
            c.execute("DELETE FROM seguridad_migraciones")
        seguridad.preparar()
        with db.obtener_conexion() as c:
            self.assertEqual(c.execute("SELECT mfa_secreto,mfa_ultimo,solo_local FROM usuarios WHERE usuario='prueba'").fetchone(),(None,-1,0))
        self.assertIsNone(seguridad.identidad(token))
        datos,e=seguridad.ingresar("prueba","Clave temporal segura","pc2")
        self.assertEqual(e,200)
        seguridad.preparar()
        self.assertEqual(seguridad.identidad(datos["token"]),"administrador")
    def test_inactividad_no_es_refrescada_por_consultas(self):
        with patch.object(seguridad.time,"time",return_value=3000):
            token=self.entrar()
        for instante in range(3060,3900,60):
            with patch.object(seguridad.time,"time",return_value=instante):
                self.assertEqual(seguridad.identidad(token,actividad=False),"administrador")
        with patch.object(seguridad.time,"time",return_value=3900):
            self.assertIsNone(seguridad.identidad(token,actividad=False))
    def test_cuentas_y_contrasena_estable(self):
        self.entrar()
        clave="Frase segura para Gerencia"
        seguridad.crear_cuenta("prueba","nueva.gerencia",clave,"gerencia")
        datos,estado=seguridad.ingresar("nueva.gerencia",clave,"pc2")
        self.assertEqual(estado,200)
        self.assertEqual(seguridad.identidad(datos["token"]),"gerencia")
        seguridad.salir(datos["token"])
        self.assertEqual(seguridad.ingresar("nueva.gerencia",clave,"pc2")[1],200)
        nueva="Otra frase segura de gerencia"
        seguridad.asignar_clave_temporal("prueba","nueva.gerencia",nueva)
        datos,estado=seguridad.ingresar("nueva.gerencia",nueva,"pc2")
        self.assertEqual(estado,200)
        seguridad.cambiar_estado_cuenta("prueba","nueva.gerencia",False)
        self.assertIsNone(seguridad.identidad(datos["token"]))
    def test_admin_no_se_deshabilita_a_si_mismo(self):
        self.entrar()
        with self.assertRaises(ValueError): seguridad.cambiar_estado_cuenta("prueba","prueba",False)
    def test_auditoria_no_contiene_secretos(self):
        token=self.entrar()
        eventos=str(seguridad.listar_eventos("prueba"))
        self.assertNotIn(token,eventos); self.assertNotIn("Clave temporal segura",eventos)
        self.assertIn("Inicio de sesión",eventos)
    def test_recuperacion_cifrada_y_previos_cifrados(self):
        self.entrar()
        antes=self.cantidad_obras()
        copia=respaldos.crear_respaldo_protegido()
        self.assertTrue(copia.read_bytes().startswith(b"SEFEL1\n"))
        db.agregar_obra("Cambio posterior","")
        previo=respaldos.recuperar_protegido(copia)
        self.assertEqual(antes,self.cantidad_obras())
        self.assertEqual(previo.suffix,".sefel")
        self.assertFalse(list(respaldos.CARPETA_RESPALDOS.glob("*.db")))
    def test_respaldo_corrupto_no_modifica_bd(self):
        copia=respaldos.crear_respaldo_protegido()
        datos=bytearray(copia.read_bytes()); datos[30]^=1; copia.write_bytes(datos)
        huella=self.huella()
        with self.assertRaises(ValueError): respaldos.recuperar_protegido(copia)
        self.assertEqual(huella,self.huella())
    def test_panel_y_revision(self):
        anterior=mantenimiento.revision(); n=self.cantidad_obras()
        db.agregar_obra("Panel","")
        self.assertGreater(mantenimiento.revision(),anterior)
        self.assertEqual(db.obtener_panel_inicio()["obras"],n+1)
    def test_respaldo_programado_informa_estado(self):
        self.entrar()
        self.assertTrue(mantenimiento.configurar("prueba",True,12))
        info=mantenimiento.ejecutar("prueba")
        self.assertEqual(info["intervalo"],12)
        self.assertTrue(info["nombre"].endswith(".sefel"))
        self.assertIsNotNone(info["ultimo"])
    def test_excel_texto_no_ejecutable_y_numero(self):
        ruta=self.dir/"reporte.xlsx"
        crear_libro(ruta,"Recursos",["Descripción","Monto"],[("=1+1",1234.56)])
        wb=load_workbook(ruta)
        try:
            self.assertEqual(wb.active["A4"].data_type,"s")
            self.assertEqual(wb.active["B4"].value,1234.56)
            self.assertEqual(wb.active.freeze_panes,"A4")
        finally: wb.close()
    def test_excel_detalle_indices(self):
        ruta=self.dir/"p.xlsx"
        resultado={"cotizacion":[1,"Cliente","Obra","2026-12-18",7,12,15,19,"Emitido"],
                   "detalles":[[1,2,"PAR-1","Instalación","un",2,150,300]],"totales":{"total":300}}
        with patch.object(api,"obtener_cotizacion_completa",return_value=resultado):
            reporte_presupuesto_detallado(ruta,1)
        wb=load_workbook(ruta)
        try: self.assertEqual([c.value for c in wb.active[4]],["PAR-1","Instalación","un",2,150,300])
        finally: wb.close()

class ValidacionInteraccion(unittest.TestCase):
    def test_textos_invisibles_y_control(self):
        from sefel.validaciones import texto,ErrorValidacion
        for valor in ("Obra\u202e.exe","Recurso\u200b","A\x1b","Nombre\nOtro"):
            with self.subTest(valor=valor),self.assertRaises(ErrorValidacion):
                texto(valor,"Nombre")
        self.assertEqual(texto("  Instalacio\u0301n  ","Nombre"),"Instalación")
        self.assertEqual(texto("Línea 1\nLínea 2","Descripción",1000,True,True),"Línea 1\nLínea 2")
    def test_decimales_y_notacion_ambigua(self):
        from sefel.presentacion import numero_entrada
        from sefel.validaciones import ErrorValidacion
        for valor in ("1,234.5","1e6","1_000","NaN","Infinity","-3","1 000"):
            with self.subTest(valor=valor),self.assertRaises(ErrorValidacion):
                numero_entrada(valor,"Precio")
        self.assertEqual(numero_entrada("1.234,5","Precio"),1234.5)
        self.assertEqual(numero_entrada("12,75","Precio"),12.75)
        self.assertEqual(numero_entrada("12.75","Precio"),12.75)
    def test_focus_en_primer_campo_invalido(self):
        from unittest.mock import MagicMock
        from sefel.interfaz_profesional import validar_formulario
        from sefel.validaciones import texto,ErrorValidacion
        nombre=MagicMock(); nombre.get.return_value="   "
        precio=MagicMock()
        with self.assertRaises(ErrorValidacion):
            validar_formulario({"nombre":nombre,"precio":precio},{"nombre":lambda v:texto(v,"Nombre"),"precio":float})
        nombre.focus_set.assert_called_once()
        precio.get.assert_not_called()

class AutorizacionFinal(API):
    # No se duplica la suite API anterior al cargar este módulo: se añaden
    # comprobaciones con la misma infraestructura y datos temporales.
    def test_gerencia_no_gestiona_usuarios_ni_respaldos(self):
        db.crear_usuario("gerencia_test","Frase larga de gerencia","gerencia")
        token=self.iniciar("gerencia_test","Frase larga de gerencia")
        for operacion in ("listar_usuarios","crear_cuenta","listar_eventos","estado_respaldos","crear_respaldo"):
            self.assertEqual(self.post("auth",operacion,{},token).status_code,403)
    def test_ticket_no_autoriza_api(self):
        # Los tickets antiguos no autorizan operaciones ni cambios de clave.
        ticket="a"*43
        r=self.post("auth","completar_acceso",{"ticket":ticket,"nueva":"Nueva frase segura"})
        self.assertEqual(r.status_code,401)
        self.assertEqual(self.post("gestion","obtener_obras",{},ticket).status_code,401)
    def test_json_duplicado_no_se_ejecuta(self):
        token=self.iniciar()
        antes=self.cantidad_obras()
        with patch.dict(os.environ,{"SEFEL_SERVICIO":"gestion"}):
            r=self.http.post("/api/agregar_obra/",'{"args":["Obra A",""],"args":["Obra B",""]}',
                content_type="application/json",HTTP_AUTHORIZATION="Bearer "+token)
        self.assertEqual(r.status_code,400)
        self.assertEqual(self.cantidad_obras(),antes)
    def test_valores_invisibles_no_se_guardan(self):
        token=self.iniciar()
        antes=self.cantidad_obras()
        self.assertEqual(self.post("gestion","agregar_obra",{"args":["Obra\u202e A",""]},token).status_code,400)
        self.assertEqual(self.cantidad_obras(),antes)
    def test_admin_api_no_requiere_segundo_factor(self):
        r=self.post("auth","login",{"usuario":"prueba","clave":"Clave temporal segura"})
        self.assertEqual(r.status_code,200)
        token=r.json()["token"]
        self.assertEqual(self.post("auth","listar_usuarios",{},token).status_code,200)
        self.assertEqual(self.post("auth","login",{"usuario":"prueba","clave":"Clave temporal segura"}).status_code,409)
    def test_tls_requerido(self):
        with patch.dict(os.environ,{"SEFEL_TLS":"1"}):
            self.assertEqual(self.post("auth","login",{"usuario":"prueba","clave":"Clave temporal segura"}).status_code,403)

if __name__=="__main__": unittest.main(verbosity=2)

def load_tests(loader,tests,pattern):
    suite=unittest.TestSuite(loader.loadTestsFromTestCase(SeguridadFinal))
    suite.addTests(loader.loadTestsFromTestCase(ValidacionInteraccion))
    for nombre in ("test_gerencia_no_gestiona_usuarios_ni_respaldos","test_ticket_no_autoriza_api","test_tls_requerido","test_json_duplicado_no_se_ejecuta","test_valores_invisibles_no_se_guardan","test_admin_api_no_requiere_segundo_factor"):
        suite.addTest(AutorizacionFinal(nombre))
    return suite
