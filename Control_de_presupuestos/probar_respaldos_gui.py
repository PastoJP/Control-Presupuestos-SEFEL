"""Comprueba opciones, confirmaciones y retorno de la ventana gráfica de copias."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from contextlib import ExitStack
import unittest
import respaldos_gui as gui


class RespaldosGraficos(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name)
        self.base = self.raiz / "servidor.db"
        self.base.touch()
        self.ventana = Mock()
        self.botones = {}
        pila = ExitStack()
        self.addCleanup(pila.close)
        for objeto, atributo, valor in [
            (gui.tk, "Tk", self.ventana),
            (gui.tk, "Label", Mock()),
            (gui.tk, "StringVar", Mock()),
            (gui.ttk, "Frame", Mock()),
            (gui.ttk, "Label", Mock()),
            (gui.ttk, "Progressbar", Mock()),
        ]:
            pila.enter_context(patch.object(objeto, atributo, return_value=valor))
        def boton(*args, **kwargs):
            control = Mock()
            self.botones[kwargs["text"]] = (control, kwargs["command"])
            return control
        pila.enter_context(patch.object(gui.ttk, "Button", side_effect=boton))
        pila.enter_context(patch.object(gui.bd, "BASE_DATOS", self.base))
        pila.enter_context(patch.object(gui.bd, "CARPETA_RESPALDOS", self.raiz))
        pila.enter_context(patch.object(gui.bd, "carpeta_cifrada", return_value=None))
        pila.enter_context(patch.object(gui.threading, "Thread", side_effect=lambda target, **kw: Mock(start=target)))
        self.msg = pila.enter_context(patch.object(gui, "messagebox"))
        self.dialogo = pila.enter_context(patch.object(gui.simpledialog, "askstring"))

    def test_abrir_no_crea_copias_automaticas(self):
        with patch.object(gui.bd, "crear_respaldo_protegido") as crear:
            gui.main()
            crear.assert_not_called()
        self.botones["Volver al inicio"][1]()
        self.ventana.destroy.assert_called_once()

    def test_sin_base_desactiva_operaciones_que_la_necesitan(self):
        self.base.unlink()
        gui.main()
        for etiqueta in ("Crear respaldo cifrado (recomendado)", "Verificar integridad de la base",
                         "Crear respaldo SQLite sin cifrar"):
            self.botones[etiqueta][0].configure.assert_called_with(state="disabled")
        self.botones["Restaurar respaldo"][0].configure.assert_called_with(state="normal")

    def test_cifrado_muestra_ruta_tras_completar(self):
        gui.main()
        with patch.object(gui.bd, "crear_respaldo_protegido", return_value=self.raiz / "copia.sefel") as crear:
            self.botones["Crear respaldo cifrado (recomendado)"][1]()
            crear.assert_called_once()
            self.ventana.after.call_args.args[1]()
        self.msg.showinfo.assert_called_once()
        self.assertIn("copia.sefel", self.msg.showinfo.call_args.args[1])

    def test_plaintext_requiere_confirmacion(self):
        gui.main()
        self.dialogo.return_value = None
        with patch.object(gui.bd, "crear_respaldo") as crear:
            self.botones["Crear respaldo SQLite sin cifrar"][1]()
            crear.assert_not_called()

    def test_restaurar_requiere_confirmacion(self):
        gui.main()
        self.dialogo.return_value = "NO"
        with patch.object(gui.filedialog, "askopenfilename", return_value=str(self.raiz / "copia.sefel")), \
             patch.object(gui.bd, "recuperar_protegido") as restaurar:
            self.botones["Restaurar respaldo"][1]()
            restaurar.assert_not_called()
