"""Regresión de la entrada BAT y del asistente, sin ejecutar Windows ni servicios."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import inicio_sefel as inicio
import instalador


class InstaladorBAT(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name)
        (self.raiz / instalador.LOCK).write_text("dependencias de prueba")
        (self.raiz / "lanzador.py").touch()

    def entorno_simulado(self):
        """Representa el resultado de una preparación, sin binarios reales."""
        for nombre in (".venv/pyvenv.cfg", ".venv/Scripts/python.exe",
                       ".venv/Scripts/pythonw.exe"):
            archivo = self.raiz / nombre
            archivo.parent.mkdir(parents=True, exist_ok=True)
            archivo.touch()

    def test_carpeta_unica(self):
        self.assertEqual(inicio.APP_ROOT, instalador.ROOT)
        self.assertTrue((instalador.ROOT / "Instalar.bat").is_file())
        self.assertEqual(inicio.cargar_preparacion(instalador.ROOT).ROOT, instalador.ROOT)

    def test_admite_solo_las_entradas_actuales(self):
        for nombre in ("Instalar.bat", "SEFEL.exe", "Servidor.exe", "Abrir_SEFEL.exe"):
            (self.raiz / nombre).touch()
        with patch.object(instalador, "ROOT", self.raiz):
            instalador.validar_paquete()
            for archivo in ("Instalar_SEFEL.exe", "viejo.bat", "crear_accesos.ps1",
                            "instalador.iss", "viejo.cmd", "Servidor.bat", "Abrir_SEFEL.bat"):
                ruta = self.raiz / archivo
                ruta.touch()
                with self.assertRaises(RuntimeError):
                    instalador.validar_paquete()
                ruta.unlink()

    def test_bat_rutas_y_resultado(self):
        contenido = (instalador.ROOT / "Instalar.bat").read_bytes()
        self.assertIn(b'pushd "%~dp0"', contenido)
        self.assertIn(b'py -3 "inicio_sefel.py"', contenido)
        self.assertIn(b'python "inicio_sefel.py"', contenido)
        self.assertIn(b'exit /b %SEFEL_RESULTADO%', contenido)
        self.assertNotIn(b'powershell', contenido.lower())
        self.assertNotIn(b'\n', contenido.replace(b'\r\n', b''))

    def test_marca_requiere_entorno_completo(self):
        self.assertFalse(inicio.instalacion_lista(self.raiz))
        with self.assertRaises(RuntimeError):
            inicio.guardar_preparacion(self.raiz)
        self.entorno_simulado()
        inicio.guardar_preparacion(self.raiz)
        self.assertTrue(inicio.instalacion_lista(self.raiz))
        (self.raiz / ".venv/Scripts/pythonw.exe").unlink()
        self.assertFalse(inicio.instalacion_lista(self.raiz))

    def test_cambio_de_dependencias_invalida_marca(self):
        self.entorno_simulado()
        inicio.guardar_preparacion(self.raiz)
        (self.raiz / instalador.LOCK).write_text("otras dependencias")
        self.assertFalse(inicio.instalacion_lista(self.raiz))

    def test_primera_instalacion_no_abre_selector(self):
        preparacion = Mock()
        def preparar(**kwargs):
            self.entorno_simulado()
            kwargs["al_completar"]()
            return 0
        preparacion.main.side_effect = preparar
        with patch.object(inicio, "cargar_preparacion", return_value=preparacion), \
             patch.object(inicio, "selector") as selector:
            self.assertEqual(inicio.main(self.raiz), 0)
            self.assertTrue(inicio.instalacion_lista(self.raiz))
            selector.assert_not_called()

    def test_instalacion_completada_no_reinstala_ni_abre(self):
        self.entorno_simulado()
        inicio.guardar_preparacion(self.raiz)
        preparacion = Mock()
        preparacion.main.return_value = 0
        with patch.object(inicio, "cargar_preparacion", return_value=preparacion), \
             patch.object(inicio, "selector") as selector:
            self.assertEqual(inicio.main(self.raiz), 0)
            preparacion.main.assert_called_once_with(ya_instalado=True)
            selector.assert_not_called()

    def test_opciones_avanzadas_solo_por_peticion(self):
        self.entorno_simulado()
        inicio.guardar_preparacion(self.raiz)
        preparacion = Mock()
        with patch.object(inicio, "cargar_preparacion", return_value=preparacion), \
             patch.object(inicio, "selector") as selector:
            self.assertEqual(inicio.main(self.raiz, opciones=True), 0)
            preparacion.main.assert_not_called()
            selector.assert_called_once_with(self.raiz)

    def test_opciones_avanzadas_requieren_instalacion(self):
        with patch.object(inicio, "cargar_preparacion", return_value=Mock()), \
             patch.object(inicio, "selector") as selector:
            with self.assertRaises(RuntimeError):
                inicio.main(self.raiz, opciones=True)
            selector.assert_not_called()

    def test_fallo_no_abre_ni_crea_marca(self):
        preparacion = Mock()
        preparacion.main.return_value = 1
        with patch.object(inicio, "cargar_preparacion", return_value=preparacion), \
             patch.object(inicio, "selector") as selector:
            self.assertEqual(inicio.main(self.raiz), 1)
            selector.assert_not_called()
            self.assertFalse((self.raiz / inicio.MARCA).exists())

    def test_selector_conserva_servidor_cliente_respaldos(self):
        self.entorno_simulado()
        inicio.guardar_preparacion(self.raiz)
        self.assertEqual(inicio.comando_apertura(self.raiz, "servidor")[-1],
                         str(self.raiz / "lanzador.py"))
        self.assertEqual(inicio.comando_apertura(self.raiz, "cliente")[-1], "--cliente")
        self.assertEqual(inicio.comando_apertura(self.raiz, "respaldos")[-1],
                         str(self.raiz / "respaldos.py"))
        with self.assertRaises(ValueError):
            inicio.comando_apertura(self.raiz, "otro")


if __name__ == "__main__":
    unittest.main(verbosity=2)
