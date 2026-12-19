"""Pruebas del arranque en consola y controles previos, con procesos simulados."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import unittest
from unittest.mock import patch

import conexion_inicio as inicio
from servidor import secretos
import iniciar_servidor as supervisor


class ArranqueDirecto(unittest.TestCase):
    def test_win32_consola_del_mismo_entorno(self):
        with TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            py = raiz / "python.exe"
            py.touch()
            env = {"SEFEL_STOP_FILE": "marcador anterior"}
            with patch.object(inicio.sys, "platform", "win32"), \
                 patch.object(inicio.sys, "executable", str(raiz / "pythonw.exe")), \
                 patch.object(inicio.subprocess, "CREATE_NEW_CONSOLE", 16, create=True), \
                 patch.object(inicio.subprocess, "Popen") as abrir:
                inicio.abrir_supervisor(raiz, env)
                abrir.assert_called_once_with(
                    [str(py), str(raiz / "iniciar_servidor.py")], cwd=raiz,
                    env={"PYTHONUNBUFFERED": "1"}, creationflags=16)
                self.assertIn("SEFEL_STOP_FILE", env)

    def test_win32_interprete_ausente_no_inicia(self):
        with TemporaryDirectory() as tmp, \
             patch.object(inicio.sys, "platform", "win32"), \
             patch.object(inicio.sys, "executable", str(Path(tmp) / "pythonw.exe")), \
             patch.object(inicio.subprocess, "Popen") as abrir:
            with self.assertRaises(inicio.ErrorArranque):
                inicio.abrir_supervisor(Path(tmp), {})
            abrir.assert_not_called()

    def test_permiso_falla_antes_de_base_y_servicios(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, clear=False), \
             patch.object(supervisor, "BASE_DIR", Path(tmp)), \
             patch.object(supervisor.os, "chdir"), \
             patch.object(secretos, "carpeta_privada", side_effect=RuntimeError("secreto simulado")) as permisos, \
             patch.object(supervisor.subprocess, "Popen") as abrir:
            with self.assertRaises(RuntimeError):
                supervisor.main()
            permisos.assert_called_once()
            abrir.assert_not_called()
            self.assertFalse((Path(tmp) / "servidor.db").exists())
            log = (Path(tmp) / "servidor_inicio.log").read_text(encoding="utf-8")
            self.assertIn("Inicio directo", log)
            self.assertIn("no se inician servicios", log)
            self.assertNotIn("secreto simulado", log)

    def test_permiso_correcto_registra_resultado(self):
        with TemporaryDirectory() as tmp, patch.object(supervisor, "BASE_DIR", Path(tmp)), \
             patch.object(secretos, "carpeta_privada", return_value=Path(tmp)):
            supervisor.preparar_carpeta_privada()
            log = (Path(tmp) / "servidor_inicio.log").read_text(encoding="utf-8")
            self.assertIn("Permisos de la carpeta privada comprobados", log)


if __name__ == "__main__":
    unittest.main(verbosity=2)
