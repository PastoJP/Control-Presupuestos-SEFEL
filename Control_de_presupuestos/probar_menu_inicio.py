"""Pruebas del selector previo al login: sin arrancar procesos ni tocar datos."""
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
import inicio_menu as menu
import instalador


class Selector(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.raiz = Path(temp.name)

    def test_modos_graficos_devuelven_proceso(self):
        for modo in ("servidor", "cliente", "red", "respaldos"):
            with self.subTest(modo=modo), patch.object(menu, "abrir_python") as abrir:
                resultado = menu.ejecutar_accion(self.raiz, modo)
                self.assertIs(resultado, abrir.return_value)
                abrir.assert_called_once_with(self.raiz, "inicio_modo_gui.py",
                                              (modo,), registro="inicio_gui.log")

    def test_modo_desconocido_no_ejecuta(self):
        with patch.object(menu, "abrir_python") as abrir:
            with self.assertRaises(ValueError):
                menu.ejecutar_accion(self.raiz, "otro")
        abrir.assert_not_called()

    def test_menu_regresa_para_cada_modo(self):
        for titulo in ("Iniciar", "Conectar", "Abrir", "Configurar servidor en red"):
            with self.subTest(titulo=titulo):
                ventana = Mock()
                ventana.winfo_screenwidth.return_value = 1280
                ventana.winfo_screenheight.return_value = 800
                proceso = Mock()
                proceso.poll.side_effect = [None, 0]
                with patch.object(menu.tk, "Tk", return_value=ventana),                      patch.object(menu.tk, "Frame"), patch.object(menu.tk, "Label"),                      patch.object(menu.tk, "StringVar"), patch.object(menu.tk, "Button") as botones,                      patch.object(menu, "ejecutar_accion", return_value=proceso):
                    menu.main(self.raiz)
                    comando = next(c.kwargs["command"] for c in botones.call_args_list
                                   if c.kwargs.get("text") == titulo)
                    comando()
                    ventana.withdraw.assert_called_once()
                    ventana.destroy.assert_not_called()
                    revisar = ventana.after.call_args.args[1]
                    revisar()
                    ventana.deiconify.assert_not_called()
                    revisar()
                    ventana.deiconify.assert_called_once()
                    ventana.destroy.assert_not_called()

    def test_menu_muestra_opciones_antes_de_arrancar(self):
        ventana = Mock()
        ventana.winfo_screenwidth.return_value = 1280
        ventana.winfo_screenheight.return_value = 800
        with patch.object(menu.tk, "Tk", return_value=ventana), \
             patch.object(menu.tk, "Frame"), patch.object(menu.tk, "Label") as etiquetas, \
             patch.object(menu.tk, "StringVar"), patch.object(menu.tk, "Button") as botones, \
             patch.object(menu, "ejecutar_accion") as accion:
            menu.main(self.raiz)
        accion.assert_not_called()
        ventana.mainloop.assert_called_once()
        titulos = {llamada.kwargs.get("text") for llamada in etiquetas.call_args_list}
        self.assertTrue({"SEFEL Servidor", "SEFEL Cliente", "Respaldos y recuperación"} <= titulos)
        acciones = {llamada.kwargs.get("text") for llamada in botones.call_args_list}
        self.assertTrue({"Iniciar", "Conectar", "Abrir", "Cerrar"} <= acciones)

    def test_exe_menu_grafico_windows(self):
        binario = (Path(__file__).parent / "SEFEL.exe").read_bytes()
        cabecera = int.from_bytes(binario[60:64], "little")
        self.assertEqual(binario[:2], b"MZ")
        self.assertEqual(binario[cabecera:cabecera+4], b"PE\x00\x00")
        self.assertEqual(int.from_bytes(binario[cabecera+4:cabecera+6], "little"), 0x8664)
        self.assertEqual(int.from_bytes(binario[cabecera+92:cabecera+94], "little"), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
