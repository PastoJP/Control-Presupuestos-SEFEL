"""Regresión de las entradas directas. Simula arranque sin tocar datos reales."""
import errno
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import inicio_local as local
import iniciar_servidor as supervisor
from comprobacion_archivos import ARCHIVOS_SERVIDOR


class InicioLocal(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name)
        for nombre in ARCHIVOS_SERVIDOR:
            p = self.raiz / nombre
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# modulo de prueba\n")
        entorno = patch.dict(os.environ, {
            "SEFEL_HOST": "192.168.1.2", "SEFEL_BIND": "0.0.0.0",
            "SEFEL_TLS": "0", "SEFEL_STOP_FILE": "marcador anterior",
        })
        self.addCleanup(entorno.stop)
        entorno.start()

    def test_local_siempre_tls_y_loopback(self):
        local.configurar_local(self.raiz)
        self.assertEqual(os.environ["SEFEL_TLS"], "1")
        self.assertEqual(os.environ["SEFEL_HOST"], "127.0.0.1")
        self.assertEqual(os.environ["SEFEL_BIND"], "127.0.0.1")
        self.assertEqual(os.environ["SEFEL_HOSTS"], "localhost,127.0.0.1")
        self.assertNotIn("SEFEL_STOP_FILE", os.environ)
        self.assertEqual(os.environ["SEFEL_DB_PATH"], str(self.raiz / "servidor.db"))
        self.assertEqual(os.environ["SEFEL_PRIVADO"], str(self.raiz / ".sefel-private"))
        self.assertEqual(os.environ["SEFEL_CERTIFICADO"], str(self.raiz / "certificado_SEFEL.pem"))

    def test_servidor_invoca_supervisor_directamente(self):
        with patch.object(local, "ROOT", self.raiz), \
             patch.object(supervisor, "main") as iniciar, \
             patch.object(local, "esperar_conexion") as comprobar:
            self.assertEqual(local.main(["servidor"]), 0)
            iniciar.assert_called_once_with()
            comprobar.assert_not_called()

    def test_cliente_solo_abre_login_si_verifica_tres_servicios(self):
        app = Mock()
        with patch.object(local, "ROOT", self.raiz), \
             patch.object(local, "esperar_conexion", return_value=True) as verificar, \
             patch.dict(sys.modules, {"app": app}), \
             patch.object(supervisor, "main") as iniciar:
            self.assertEqual(local.main(["cliente"]), 0)
            verificar.assert_called_once_with("127.0.0.1", self.raiz / "certificado_SEFEL.pem", plazo=30)
            app.main.assert_called_once_with()
            iniciar.assert_not_called()

    def test_cliente_sin_servidor_no_abre_ni_inicia(self):
        with patch.object(local, "ROOT", self.raiz), \
             patch.object(local, "esperar_conexion", return_value=False), \
             patch.dict(sys.modules, {"app": Mock()}) as modulos, \
             patch.object(supervisor, "main") as iniciar:
            self.assertEqual(local.main(["cliente"]), 1)
            modulos["app"].main.assert_not_called()
            iniciar.assert_not_called()

    def test_secreto_denegado_no_inicia_servidor(self):
        error = PermissionError(errno.EACCES, "Permission denied",
                                str(self.raiz / "servidor/secretos.py"))
        with patch.object(local, "ROOT", self.raiz), \
             patch.object(Path, "read_bytes", side_effect=error), \
             patch.object(supervisor, "main") as iniciar:
            self.assertEqual(local.main(["servidor"]), 1)
            iniciar.assert_not_called()
        self.assertIn("acceso denegado", (self.raiz / "servidor_inicio.log").read_text(encoding="utf-8"))
        self.assertFalse((self.raiz / "servidor.db").exists())
        self.assertFalse((self.raiz / ".sefel-private").exists())

    def test_no_reintenta_permiso_privado_fallido(self):
        with patch.object(local, "ROOT", self.raiz), \
             patch.object(supervisor, "main", side_effect=RuntimeError("permisos")) as iniciar:
            self.assertEqual(local.main(["servidor"]), 1)
            iniciar.assert_called_once()

    def test_exe_usan_entorno_local_y_modos_fijos(self):
        raiz = Path(__file__).resolve().parent
        fuente = (raiz / "herramientas" / "inicio_windows.c").read_text(encoding="utf-8")
        for literal in ("inicio_local.py", "inicio_sefel.py", "--opciones", "servidor",
                        "cliente", "GetModuleFileNameW", "CreateProcessW(python, linea",
                        "WaitForSingleObject", "SetConsoleCtrlHandler"):
            self.assertIn(literal, fuente)
        for patron in ("shell=True", "CREATE_NO_WINDOW", "TerminateProcess", "cmd.exe", "powershell"):
            self.assertNotIn(patron, fuente)
        self.assertIn(r".venv\\Scripts\\python.exe", fuente)
        for nombre in ("Servidor.exe", "Abrir_SEFEL.exe"):
            binario = (raiz / nombre).read_bytes()
            # Cabecera DOS, firma PE32+ y Machine AMD64 de Windows.
            self.assertEqual(binario[:2], b"MZ")
            cabecera = int.from_bytes(binario[60:64], "little")
            self.assertEqual(binario[cabecera:cabecera+4], b"PE\x00\x00")
            self.assertEqual(int.from_bytes(binario[cabecera+4:cabecera+6], "little"), 0x8664)
            self.assertEqual(int.from_bytes(binario[cabecera+24:cabecera+26], "little"), 0x20b)
            # Subsistema Windows de consola, no GUI oculta.
            self.assertEqual(int.from_bytes(binario[cabecera+92:cabecera+94], "little"), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
