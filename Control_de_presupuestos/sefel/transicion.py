"""Cambio de módulos sin vaciar primero la ventana principal."""
from contextlib import contextmanager
import tkinter as tk

from .styles import COLOR_FONDO
from .interfaz_profesional import hijos_python


@contextmanager
def preparar_pantalla(vista):
    """Construye la nueva vista fuera de pantalla y la presenta una sola vez.

    La ventana raíz se conserva para menús, diálogos y sesión. Cada módulo
    recibe un contenedor propio: mientras se preparan sus controles y datos
    iniciales, la vista anterior sigue visible. Si construir falla, se retira
    solo el contenedor incompleto, conservando la vista que ya funcionaba.
    """
    raiz = vista.ventana
    anteriores = [w for w in hijos_python(raiz) if not isinstance(w, tk.Menu)]
    marco = tk.Frame(raiz, bg=COLOR_FONDO, bd=0, highlightthickness=0)
    vista.contenedor = marco
    try:
        yield marco
        # place cubre la zona cliente sin desmontar la pantalla anterior.
        # No se ejecuta update(): solo se resuelve la geometría y el dibujo,
        # sin procesar pulsaciones ni temporizadores durante el intercambio.
        # Si hay una vista anterior, el contenedor nuevo se dibuja detrás de
        # ella. Así ni siquiera se necesita mostrar un marco vacío mientras Tk
        # distribuye sus tablas y controles con el tamaño real de la ventana.
        if anteriores:
            marco.lower()
        marco.place(x=0, y=0, relwidth=1, relheight=1)
        raiz.update_idletasks()
        marco.lift()
        raiz.update_idletasks()
    except BaseException:
        if marco.winfo_exists():
            marco.destroy()
        raise
    # Este evento Destroy cancela la sincronización de la vista saliente.
    for widget in anteriores:
        if widget.winfo_exists():
            widget.destroy()
