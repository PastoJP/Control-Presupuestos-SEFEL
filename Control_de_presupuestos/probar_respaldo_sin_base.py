"""Regresiones para una instalación nueva o que aún no pudo iniciar."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
import io
from contextlib import redirect_stdout
import unittest
import os

import respaldos
import sesion_gui


class RespaldoSinBase(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.raiz = Path(t.name)
        self.bd = self.raiz / "servidor.db"
        self.privada = self.raiz / ".sefel-private"
        self.carpeta = self.raiz / "copias"
        for contexto in (
            patch.object(respaldos, "BASE_DIR", self.raiz),
            patch.object(respaldos, "BASE_DATOS", self.bd),
            patch.object(respaldos, "CARPETA_RESPALDOS", self.carpeta),
            patch.dict(os.environ, {"SEFEL_PRIVADO": str(self.privada)}),
        ):
            contexto.start()
            self.addCleanup(contexto.stop)

    def comprobar_sin_efectos(self):
        self.assertFalse(self.bd.exists())
        self.assertFalse(self.carpeta.exists())
        self.assertFalse(self.privada.exists())
        self.assertEqual(list(self.raiz.iterdir()), [])

    def test_cifrado_sin_bd_no_crea_claves_ni_carpeta(self):
        with self.assertRaisesRegex(FileNotFoundError, "SEFEL Servidor"):
            respaldos.crear_respaldo_protegido()
        self.comprobar_sin_efectos()

    def test_sqlite_sin_bd_no_crea_archivos(self):
        with self.assertRaisesRegex(FileNotFoundError, "SEFEL Servidor"):
            respaldos.crear_respaldo()
        self.comprobar_sin_efectos()

    def test_funcion_interna_cifrada_valida_primero(self):
        with self.assertRaisesRegex(FileNotFoundError, "SEFEL Servidor"):
            respaldos._crear_respaldo_protegido()
        self.comprobar_sin_efectos()

    def test_listar_restauracion_vacia_no_crea_identidad(self):
        salida = io.StringIO()
        with redirect_stdout(salida):
            respaldos.restaurar_respaldo()
        self.assertIn("No existen respaldos disponibles", salida.getvalue())
        self.comprobar_sin_efectos()

    def test_menu_sin_bd_no_exige_confirmacion_sqlite(self):
        salida = io.StringIO()
        with redirect_stdout(salida), patch("builtins.input", side_effect=["1", "3", "5", "4"]) as input_mock:
            respaldos.menu()
        self.assertEqual(input_mock.call_count, 4)
        self.assertIn("base central aún no disponible", salida.getvalue())
        self.assertIn("SEFEL Servidor", salida.getvalue())
        self.comprobar_sin_efectos()

    def test_menu_distingue_bd_existe_pero_invalida(self):
        self.bd.write_bytes(b"contenido no SQLite")
        salida = io.StringIO()
        with redirect_stdout(salida), patch("builtins.input", side_effect=["3", "4"]):
            respaldos.menu()
        self.assertIn("no superó la comprobación de integridad", salida.getvalue())
        self.assertEqual(self.bd.read_bytes(), b"contenido no SQLite")

    def test_puertos_ocupados_base_faltante_explicados(self):
        with patch.object(sesion_gui, "verificar_ronda", return_value=False), \
             patch.object(sesion_gui, "puertos_en_uso", return_value=[8000, 8001, 8002]), \
             patch.object(sesion_gui, "abrir_python") as abrir:
            with self.assertRaisesRegex(RuntimeError, "todavía no tiene una base central"):
                sesion_gui.ejecutar_sesion(self.raiz, "servidor", sesion_gui.construir_entorno(self.raiz, "servidor"), Mock(), Mock(), Mock())
            abrir.assert_not_called()
        self.comprobar_sin_efectos()


if __name__ == "__main__":
    unittest.main(verbosity=2)
