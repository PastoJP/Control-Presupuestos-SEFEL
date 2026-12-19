"""Regresiones de la distribución fuente 3.1.5; no ejecutan instaladores reales."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import instalador


class DistribucionRevisada(unittest.TestCase):
    def test_lock_con_hashes(self):
        """Cada dependencia queda versionada con al menos un hash SHA-256."""
        lineas = [s for s in (instalador.ROOT / instalador.LOCK).read_text().splitlines()
                  if s and not s.startswith("#")]
        self.assertEqual(len(lineas), 16)
        for linea in lineas:
            self.assertRegex(linea, r"^[\w.-]+==[\w.]+(?: --hash=sha256:[a-f0-9]{64})+$")

    def test_comando_pip_explicito(self):
        """No se aceptan archivos sin hash ni compilación desde distribuciones fuente."""
        comando = instalador.comando_dependencias("python")
        self.assertEqual(comando[:5], ["python", "-m", "pip", "--isolated", "install"])
        self.assertIn("https://pypi.org/simple", comando)
        self.assertIn("--require-hashes", comando)
        self.assertIn("--only-binary=:all:", comando)

    def test_rechaza_mezcla(self):
        """Una versión retirada no debe combinarse con una instalación nueva."""
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            (raiz / instalador.LOCK).touch()
            (raiz / "lanzador.py").touch()
            with patch.object(instalador, "ROOT", raiz):
                instalador.validar_paquete()
                for extension in (".exe", ".bat", ".ps1"):
                    archivo = raiz / ("anterior" + extension)
                    archivo.touch()
                    with self.assertRaises(RuntimeError):
                        instalador.validar_paquete()
                    archivo.unlink()

    def test_rechaza_paquete_incompleto(self):
        with tempfile.TemporaryDirectory() as d, patch.object(instalador, "ROOT", Path(d)):
            with self.assertRaises(RuntimeError):
                instalador.validar_paquete()

    def test_error_detiene_instalacion(self):
        """Un fallo de pip nunca debe presentarse como instalación completada."""
        with tempfile.TemporaryDirectory() as d:
            raiz = Path(d)
            (raiz / instalador.LOCK).touch()
            (raiz / "lanzador.py").touch()
            py = raiz / ".venv" / "Scripts" / "python.exe"
            py.parent.mkdir(parents=True)
            py.touch()
            pasos = []
            with patch.object(instalador, "ROOT", raiz), patch.object(instalador, "PYTHON", py), \
                 patch.object(instalador.subprocess, "run", side_effect=subprocess.CalledProcessError(1, ["pip"])):
                with self.assertRaises(subprocess.CalledProcessError):
                    instalador.instalar(lambda n, m: pasos.append(n))
            self.assertNotIn(100, pasos)

    def test_arranque_transparente(self):
        """El arranque no altera las políticas ni emplea comandos inline."""
        for nombre in ("instalador.py", "lanzador.py", "conexion_inicio.py", "iniciar_servidor.py"):
            fuente = (instalador.ROOT / nombre).read_text(encoding="utf-8")
            for patron in ("ExecutionPolicy", "CREATE_NO_WINDOW", "shell=True"):
                self.assertNotIn(patron, fuente)
        fuente = (instalador.ROOT / "lanzador.py").read_text(encoding="utf-8")
        self.assertIn("red=tk.BooleanVar(value=False)", fuente)
        # El arranque directo conserva la verificación TLS.
        self.assertIn("preparar_conexion", fuente)
        verificador = (instalador.ROOT / "conexion_inicio.py").read_text(encoding="utf-8")
        self.assertIn("ssl.PROTOCOL_TLS_CLIENT", verificador)
        self.assertIn("iniciar_servidor.py", verificador)


if __name__ == "__main__":
    unittest.main(verbosity=2)
