"""Regresiones simuladas de instalación y cierre, sin escritorio Windows."""
from contextlib import ExitStack
from unittest.mock import patch
import subprocess
import unittest

import instalador


class Variable:
    """Representa una variable Tk sin necesitar escritorio gráfico."""
    def __init__(self, value=None):
        self.valor = value

    def set(self, value):
        self.valor = value

    def get(self):
        return self.valor


class Widget:
    """Registra el texto y estado para comprobar acciones reales de la interfaz."""
    def __init__(self, *args, **kwargs):
        self.opciones = dict(kwargs)
        self.visible = False

    def pack(self, **kwargs):
        self.visible = True

    def pack_forget(self):
        self.visible = False

    def configure(self, **kwargs):
        self.opciones.update(kwargs)

    def __setitem__(self, key, value):
        self.opciones[key] = value


class Hilo:
    """Ejecuta el trabajo en forma determinista durante la simulación."""
    def __init__(self, target, daemon):
        self.target = target

    def start(self):
        self.target()


class Ventana(Widget):
    """Bucle mínimo de eventos: simula pulsaciones y tareas de Tkinter."""
    def __init__(self, escenario):
        super().__init__()
        self.escenario = escenario
        self.eventos = []
        self.botones = []
        self.casillas = []
        self.terminada = False
        self.finalizado = False

    def title(self, texto):
        pass

    def geometry(self, texto):
        pass

    def minsize(self, ancho, alto):
        pass

    def protocol(self, evento, funcion):
        self.cerrar = funcion

    def after(self, ms, funcion):
        self.eventos.append(funcion)

    def destroy(self):
        self.terminada = True

    def mainloop(self):
        boton = self.botones[-1]
        if self.escenario == "cancelar":
            self.cerrar()
            return
        assert not self.eventos, "No se debe autoiniciar la instalación"
        if boton.opciones["text"] == "Instalar":
            boton.opciones["command"]()
            for _ in range(30):
                if self.terminada or not self.eventos:
                    break
                self.eventos.pop(0)()
        assert not self.casillas, "El instalador no debe ofrecer apertura automática"
        if boton.opciones["text"] == "Cerrar":
            assert [b.opciones["text"] for b in self.botones if b.visible] == ["Cerrar"]
            if self.escenario == "cerrar_exito":
                self.cerrar()
            else:
                self.finalizado = True
                boton.opciones["command"]()
        else:
            assert boton.opciones["text"] == "Reintentar"
            self.cerrar()


class InstaladorGrafico(unittest.TestCase):
    def simular(self, escenario, error=False, ya_instalado=False, error_marca=False):
        ventana = Ventana(escenario)
        confirmaciones = []

        def boton(*args, **kwargs):
            control = Widget(*args, **kwargs)
            ventana.botones.append(control)
            return control

        def casilla(*args, **kwargs):
            control = Widget(*args, **kwargs)
            ventana.casillas.append(control)
            return control

        def preparar(progreso):
            progreso(35, "Instalando dependencias")
            if error:
                raise subprocess.CalledProcessError(1, ["pip"])
            progreso(100, "Verificado")

        def registrar():
            if error_marca:
                raise OSError("No se pudo publicar la marca")
            confirmaciones.append("guardada")

        with ExitStack() as stack:
            for modulo, nombre, valor in [
                (instalador.tk, "Tk", lambda: ventana),
                (instalador.tk, "Label", Widget),
                (instalador.tk, "StringVar", Variable),
                (instalador.tk, "BooleanVar", Variable),
                (instalador.ttk, "Frame", Widget),
                (instalador.ttk, "Label", Widget),
                (instalador.ttk, "Progressbar", Widget),
                (instalador.ttk, "Button", boton),
                (instalador.ttk, "Checkbutton", casilla),
                (instalador.threading, "Thread", Hilo),
            ]:
                stack.enter_context(patch.object(modulo, nombre, valor))
            mock = stack.enter_context(patch.object(instalador, "instalar", side_effect=preparar))
            resultado = instalador.main(al_completar=registrar, ya_instalado=ya_instalado)
        return resultado, ventana, mock.call_count, confirmaciones

    def test_exito_solo_cerrar(self):
        resultado, ventana, veces, confirmaciones = self.simular("manual")
        self.assertEqual((resultado, ventana.finalizado, veces, confirmaciones),
                         (0, True, 1, ["guardada"]))

    def test_cerrar_con_x_conserva_confirmacion(self):
        resultado, ventana, veces, confirmaciones = self.simular("cerrar_exito")
        self.assertEqual((resultado, ventana.finalizado, veces, confirmaciones),
                         (0, False, 1, ["guardada"]))

    def test_fallo_no_reporta_exito(self):
        resultado, ventana, veces, confirmaciones = self.simular("manual", error=True)
        self.assertEqual((resultado, ventana.finalizado, veces, confirmaciones), (1, False, 1, []))

    def test_fallo_registro_no_reporta_exito(self):
        resultado, ventana, veces, confirmaciones = self.simular("manual", error_marca=True)
        self.assertEqual((resultado, ventana.finalizado, veces, confirmaciones), (1, False, 1, []))

    def test_cancelar_sin_instalar(self):
        resultado, ventana, veces, confirmaciones = self.simular("cancelar")
        self.assertEqual((resultado, ventana.finalizado, veces, confirmaciones), (1, False, 0, []))

    def test_preparacion_existente_no_reinstala(self):
        resultado, ventana, veces, confirmaciones = self.simular("manual", ya_instalado=True)
        self.assertEqual((resultado, ventana.finalizado, veces, confirmaciones), (0, True, 0, []))


if __name__ == "__main__":
    unittest.main(verbosity=2)
