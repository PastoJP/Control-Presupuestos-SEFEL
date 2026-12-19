"""Regresión del menú lateral; no requiere abrir una ventana ni usar una BD real."""
import ast
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from sefel import navegacion
from sefel.styles import COLOR_SELECCION, COLOR_BLANCO


# Lista de resultados esperados independiente del catálogo de producción:
# si se elimina un módulo por error, la prueba detecta la diferencia.
ESPERADOS = (
    "Obras", "Recursos", "Partidas", "APU", "Presupuestos", "Cotizaciones",
    "Gastos", "Comparar costos", "Reportes",
)


class Navegacion(unittest.TestCase):
    def test_catalogo_completo_sin_duplicados(self):
        """Comprueba orden y presencia de las nueve secciones."""
        nombres = tuple(x[0] for x in navegacion.MODULOS)
        self.assertEqual(nombres, ESPERADOS)
        self.assertEqual(len(set(nombres)), 9)

    def test_destinos_reales_importables(self):
        """Todos los nombres registrados apuntan a clases existentes."""
        for etiqueta, archivo, clase in navegacion.MODULOS:
            with self.subTest(modulo=etiqueta):
                constructor = getattr(import_module("sefel." + archivo), clase)
                self.assertTrue(callable(constructor))

    def test_cada_vista_utiliza_catalogo_comun(self):
        """Las nueve vistas llaman al constructor único con su nombre activo."""
        directorio = Path(__file__).parent / "sefel"
        for etiqueta, archivo, _ in navegacion.MODULOS:
            with self.subTest(modulo=etiqueta):
                arbol = ast.parse((directorio/(archivo+".py")).read_text(encoding="utf-8"))
                llamadas = [
                    n for n in ast.walk(arbol)
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                    and n.func.id == "crear_menu_lateral"
                    and len(n.args) == 3
                ]
                self.assertEqual(len(llamadas), 1)
                self.assertEqual(ast.literal_eval(llamadas[0].args[2]), etiqueta)

    def test_botones_visibles_en_todas_las_vistas_y_roles(self):
        """Simula la construcción de las 18 combinaciones módulo/rol."""
        for rol in ("administrador", "gerencia"):
            for activo in ESPERADOS:
                with self.subTest(rol=rol, activo=activo), \
                     patch.object(navegacion.tk,"Frame"), \
                     patch.object(navegacion.tk,"Label"), \
                     patch.object(navegacion.tk,"Button") as boton:
                    vista = SimpleNamespace(ventana=Mock(), usuario="usuario_prueba",
                                            rol=rol, cerrar_sesion=Mock())
                    navegacion.crear_menu_lateral(Mock(),vista,activo)
                    configuraciones = [c.kwargs for c in boton.call_args_list]
                    self.assertEqual(tuple(c["text"] for c in configuraciones),
                                     ("Cerrar sesión",)+ESPERADOS)
                    for c in configuraciones[1:]:
                        if c["text"] == activo:
                            self.assertIsNone(c["command"])
                            self.assertEqual(c["bg"], COLOR_SELECCION)
                        else:
                            self.assertTrue(callable(c["command"]))
                            self.assertEqual(c["bg"], COLOR_BLANCO)
                    self.assertIs(configuraciones[0]["command"], vista.cerrar_sesion)

    def test_todos_los_botones_abren_su_destino_con_rol_original(self):
        """Prueba todos los destinos desde cada origen, sin conectarse a la API."""
        rutas = {etiqueta:(archivo,clase) for etiqueta,archivo,clase in navegacion.MODULOS}
        for rol in ("administrador","gerencia"):
            for origen in ESPERADOS:
                with self.subTest(rol=rol, origen=origen), \
                     patch.object(navegacion.tk,"Frame"), \
                     patch.object(navegacion.tk,"Label"), \
                     patch.object(navegacion.tk,"Button") as boton, \
                     patch.object(navegacion,"import_module") as importar:
                    vista = SimpleNamespace(ventana=Mock(), usuario="usuario_prueba",
                                            rol=rol, cerrar_sesion=Mock())
                    navegacion.crear_menu_lateral(Mock(),vista,origen)
                    for llamada in boton.call_args_list[1:]:
                        datos=llamada.kwargs
                        destino = datos["text"]
                        if destino == origen:
                            continue
                        archivo,clase=rutas[destino]
                        constructor=Mock()
                        importar.return_value=SimpleNamespace(**{clase:constructor})
                        datos["command"]()
                        importar.assert_called_with("."+archivo,package="sefel")
                        constructor.assert_called_once_with(vista.ventana,vista.usuario,rol)

    def test_destino_desconocido_no_importa_modulos(self):
        """El registro cerrado impide abrir nombres que no pertenecen al menú."""
        with patch.object(navegacion, "import_module") as importar:
            with self.assertRaises(ValueError):
                navegacion.abrir_modulo(Mock(),"destino_no_permitido")
            importar.assert_not_called()

    def test_presupuestos_y_reportes_sin_navegacion_repetida(self):
        """Las acciones superiores ya no duplican Cotizaciones o Volver."""
        raiz=Path(__file__).parent/"sefel"
        for archivo in ("budget_view.py","reportes_view.py","cotizaciones_view.py"):
            with self.subTest(archivo=archivo):
                arbol=ast.parse((raiz/archivo).read_text(encoding="utf-8"))
                etiquetas=[k.value.value for n in ast.walk(arbol)
                           if isinstance(n,ast.Call) for k in n.keywords
                           if k.arg=="text" and isinstance(k.value,ast.Constant)]
                self.assertNotIn("Volver a presupuestos",etiquetas)
                self.assertNotIn("Cotizaciones",etiquetas)
                self.assertNotIn("Cerrar sesión",etiquetas)


if __name__=="__main__":
    unittest.main(verbosity=2)
