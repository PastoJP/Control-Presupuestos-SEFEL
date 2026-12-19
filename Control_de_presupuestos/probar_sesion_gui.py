"""Pruebas del flujo gráfico y de la propiedad de los procesos, sin datos reales."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
import unittest
import sesion_gui as sesion
import procesos_gui as procesos


class SesionGrafica(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name)
        self.env = sesion.construir_entorno(self.raiz, "servidor")
        self.informar = Mock()
        self.abierta = Mock()
        self.mostrar = Mock()

    def ejecutar(self, modo="servidor"):
        sesion.ejecutar_sesion(self.raiz, modo, self.env, self.informar,
                              self.abierta, self.mostrar)

    def test_tls_y_red_explicita(self):
        self.assertEqual(self.env["SEFEL_TLS"], "1")
        self.assertEqual(self.env["SEFEL_BIND"], "127.0.0.1")
        self.assertNotIn("SEFEL_STOP_FILE", self.env)
        red = sesion.construir_entorno(self.raiz, "red", "192.168.1.5", red=True)
        self.assertEqual(red["SEFEL_BIND"], "0.0.0.0")
        self.assertIn("192.168.1.5", red["SEFEL_HOSTS"])

    def test_cliente_exige_certificado(self):
        with self.assertRaises(ValueError):
            sesion.construir_entorno(self.raiz, "cliente", "127.0.0.1",
                                     self.raiz / "inexistente.pem")

    def test_propio_cierra_despues_de_app(self):
        orden = []
        servidor = Mock()
        servidor.detener.side_effect = lambda _: orden.append("detener")
        app = Mock()
        app.wait.side_effect = lambda: orden.append("app cerrada") or 0
        def verificar(*args, **kwargs):
            self.assertIs(kwargs["proceso"], servidor.proceso)
            orden.append("HTTPS")
            return True
        with patch.object(sesion, "verificar_ronda", return_value=False), \
             patch.object(sesion, "puertos_en_uso", return_value=[]), \
             patch.object(sesion, "ServidorPropio", return_value=servidor), \
             patch.object(sesion, "esperar_conexion", side_effect=verificar), \
             patch.object(sesion, "abrir_python", return_value=app) as abrir:
            self.ejecutar()
        self.assertEqual(orden, ["HTTPS", "app cerrada", "detener"])
        self.assertEqual(abrir.call_args.args[1], "app.py")
        self.abierta.assert_called_once()
        self.mostrar.assert_called_once()

    def test_fallo_verificacion_detiene_propio(self):
        with patch.object(sesion, "verificar_ronda", return_value=False), \
             patch.object(sesion, "puertos_en_uso", return_value=[]), \
             patch.object(sesion, "ServidorPropio") as servidor, \
             patch.object(sesion, "esperar_conexion", return_value=False), \
             patch.object(sesion, "abrir_python") as abrir:
            with self.assertRaises(RuntimeError):
                self.ejecutar()
            servidor.return_value.detener.assert_called_once()
            abrir.assert_not_called()

    def test_fallo_app_detiene_propio(self):
        with patch.object(sesion, "verificar_ronda", return_value=False), \
             patch.object(sesion, "puertos_en_uso", return_value=[]), \
             patch.object(sesion, "ServidorPropio") as servidor, \
             patch.object(sesion, "esperar_conexion", return_value=True), \
             patch.object(sesion, "abrir_python", side_effect=OSError("fallo")):
            with self.assertRaises(OSError):
                self.ejecutar()
            servidor.return_value.detener.assert_called_once()

    def test_servidor_existente_no_se_detiene(self):
        with patch.object(sesion, "verificar_ronda", return_value=True), \
             patch.object(sesion, "ServidorPropio") as servidor, \
             patch.object(sesion, "abrir_python") as abrir:
            abrir.return_value.wait.return_value = 0
            self.ejecutar()
            servidor.assert_not_called()

    def test_cliente_no_inicia_servidor(self):
        with patch.object(sesion, "verificar_ronda", return_value=False), \
             patch.object(sesion, "esperar_conexion", return_value=True), \
             patch.object(sesion, "CONFIG", self.raiz / "conexion.json"), \
             patch.object(sesion, "ServidorPropio") as servidor, \
             patch.object(sesion, "abrir_python") as abrir:
            abrir.return_value.wait.return_value = 0
            self.ejecutar("cliente")
            servidor.assert_not_called()
            abrir.assert_called_once()

    def test_puertos_ocupados_no_inician_nada(self):
        with patch.object(sesion, "verificar_ronda", return_value=False), \
             patch.object(sesion, "puertos_en_uso", return_value=[8000]), \
             patch.object(sesion, "ServidorPropio") as servidor, \
             patch.object(sesion, "abrir_python") as abrir:
            with self.assertRaisesRegex(RuntimeError, "8000"):
                self.ejecutar()
            servidor.assert_not_called()
            abrir.assert_not_called()

    def test_senal_de_cierre_exclusiva(self):
        proceso = Mock()
        proceso.returncode = 0
        proceso.poll.side_effect = [None, None, None, 0]
        with patch.object(sesion, "comprobar_archivos_servidor"), \
             patch.object(sesion, "abrir_python", return_value=proceso) as abrir:
            servidor = sesion.ServidorPropio(self.raiz, self.env)
            senal = servidor.senal
            self.assertEqual(abrir.call_args.kwargs["env"]["SEFEL_STOP_FILE"], str(senal))
            self.assertFalse(senal.exists())
            def esperar(timeout):
                self.assertTrue(senal.exists())
                return 0
            proceso.wait.side_effect = esperar
            servidor.detener(self.informar)
            self.assertFalse(senal.parent.exists())
            proceso.terminate.assert_not_called()
            proceso.kill.assert_not_called()

    def test_abre_python_con_registro_sin_shell_ni_flags(self):
        archivo = self.raiz / "prueba.py"
        archivo.touch()
        with patch.object(procesos.subprocess, "Popen") as abrir:
            procesos.abrir_python(self.raiz, archivo.name, ("cliente",))
        argumentos, opciones = abrir.call_args
        self.assertEqual(argumentos[0][-2:], [str(archivo), "cliente"])
        self.assertEqual(opciones["stderr"], subprocess.STDOUT)
        self.assertNotIn("creationflags", opciones)
        self.assertNotIn("shell", opciones)
        self.assertTrue((self.raiz / "inicio_gui.log").is_file())

    def test_falta_archivo_no_lanza(self):
        with patch.object(procesos.subprocess, "Popen") as abrir:
            with self.assertRaises(RuntimeError):
                procesos.abrir_python(self.raiz, "inexistente.py")
            abrir.assert_not_called()


if __name__ == "__main__":
    unittest.main()
