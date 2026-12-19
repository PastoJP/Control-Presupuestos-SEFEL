"""Regresiones del intercambio de pantallas, sin depender de un escritorio."""
import ast
from pathlib import Path
from types import SimpleNamespace
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from sefel import transicion, interfaz_profesional as interfaz, cliente_api as api
from sefel.navegacion import MODULOS


class Transiciones(unittest.TestCase):
    def setUp(self):
        self.eventos = []
        self.anterior = Mock()
        self.anterior.winfo_exists.return_value = True
        self.anterior.destroy.side_effect = lambda: self.eventos.append("retirar anterior")
        self.menu = Mock(spec=tk.Menu)
        self.raiz = Mock()
        self.raiz.winfo_children.return_value = [self.anterior, self.menu]
        self.raiz.update_idletasks.side_effect = lambda: self.eventos.append("dibujar")
        self.marco = Mock()
        self.marco.winfo_exists.return_value = True
        self.marco.place.side_effect = lambda **kw: self.eventos.append("mostrar")
        self.marco.lower.side_effect = lambda: self.eventos.append("situar detrás")
        self.marco.lift.side_effect = lambda: self.eventos.append("elevar")
        self.marco.destroy.side_effect = lambda: self.eventos.append("retirar nueva")
        self.vista = SimpleNamespace(ventana=self.raiz)

    def test_preparacion_antes_de_retirar_anterior(self):
        with patch.object(transicion.tk, "Frame", return_value=self.marco):
            with transicion.preparar_pantalla(self.vista):
                self.anterior.destroy.assert_not_called()
                self.marco.place.assert_not_called()
                self.assertIs(self.vista.contenedor, self.marco)
                self.eventos.append("construir")
        self.assertEqual(self.eventos, ["construir", "situar detrás", "mostrar", "dibujar", "elevar", "dibujar", "retirar anterior"])
        self.menu.destroy.assert_not_called()

    def test_fallo_conserva_pantalla_anterior(self):
        with patch.object(transicion.tk, "Frame", return_value=self.marco):
            with self.assertRaises(ValueError):
                with transicion.preparar_pantalla(self.vista):
                    raise ValueError("Error de construcción")
        self.assertEqual(self.eventos, ["retirar nueva"])
        self.anterior.destroy.assert_not_called()
        self.menu.destroy.assert_not_called()

    def test_fallo_al_mostrar_conserva_anterior(self):
        self.marco.place.side_effect = tk.TclError("Fallo de geometría")
        with patch.object(transicion.tk, "Frame", return_value=self.marco):
            with self.assertRaises(tk.TclError):
                with transicion.preparar_pantalla(self.vista):
                    pass
        self.anterior.destroy.assert_not_called()
        self.marco.destroy.assert_called_once()

    def test_nueve_modulos_comparten_transicion(self):
        for nombre, archivo, clase in MODULOS:
            with self.subTest(modulo=nombre):
                ruta = Path(__file__).parent / "sefel" / (archivo + ".py")
                arbol = ast.parse(ruta.read_text(encoding="utf-8"))
                vista = next(n for n in arbol.body if isinstance(n, ast.ClassDef) and n.name == clase)
                constructor = next(n for n in vista.body if isinstance(n, ast.FunctionDef) and n.name == "__init__")
                contextos = [n for n in ast.walk(constructor) if isinstance(n, ast.With)]
                self.assertTrue(any("preparar_pantalla(self)" == ast.unparse(i.context_expr)
                                    for w in contextos for i in w.items))
                marcos = [n for n in ast.walk(vista) if isinstance(n, ast.Call)
                          and ast.unparse(n.func) == "tk.Frame" and n.args]
                self.assertFalse(any(ast.unparse(n.args[0]) == "self.ventana" for n in marcos))
                self.assertEqual(sum(ast.unparse(n.args[0]) == "self.contenedor" for n in marcos), 2)


class MenuSesion(unittest.TestCase):
    def test_reutilizar_menu_mismo_usuario_y_rol(self):
        raiz = Mock(spec=tk.Tk)
        raiz._menu_sefel = None
        admin = SimpleNamespace(ventana=raiz, usuario="usuario", rol="administrador")
        siguiente = SimpleNamespace(ventana=raiz, usuario="usuario", rol="administrador")
        gerencia = SimpleNamespace(ventana=raiz, usuario="usuario", rol="gerencia")
        with patch.object(interfaz.tk, "Menu") as fabrica, patch.object(api, "TOKEN", "prueba"):
            interfaz.configurar_vista(admin)
            n = fabrica.call_count
            raiz.cget.return_value = str(raiz._menu_sefel)
            interfaz.configurar_vista(siguiente)
            self.assertEqual(fabrica.call_count, n)
            self.assertIs(raiz._vista_sefel, siguiente)
            interfaz.configurar_vista(gerencia)
            self.assertGreater(fabrica.call_count, n)
            self.assertIs(raiz._vista_sefel, gerencia)


if __name__ == "__main__":
    unittest.main(verbosity=2)
