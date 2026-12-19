"""Punto de entrada de la aplicación de escritorio SEFEL."""
import os
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import traceback
import tkinter as tk
from tkinter import messagebox

from sefel.login import LoginView
from sefel import cliente_api as api


def configurar_registro():
    """Configura un registro local de fallos para diagnosticar problemas sin mostrar trazas al usuario."""
    logger = logging.getLogger("sefel.cliente")
    logger.setLevel(logging.ERROR)
    if not logger.handlers:
        try:
            carpeta = Path.home() / "SEFEL" / "Registros"
            carpeta.mkdir(parents=True, exist_ok=True)
            manejador = RotatingFileHandler(carpeta / "aplicacion.log",
                                            maxBytes=512_000, backupCount=3, encoding="utf-8")
            manejador.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            logger.addHandler(manejador)
        except OSError:
            logger.addHandler(logging.NullHandler())
    return logger


def main():
    """Crea la ventana Tk principal, configura el manejo de errores y comienza por el acceso."""
    logger = configurar_registro()
    ventana = tk.Tk()
    ventana.minsize(850, 560)
    from sefel.interfaz_profesional import preparar_widget, confirmar_salida
    ventana.bind_all("<Map>", preparar_widget, add="+")
    ventana.bind_all("<KeyPress>", lambda e: api.registrar_actividad(), add="+")
    ventana.bind_all("<ButtonPress>", lambda e: api.registrar_actividad(), add="+")

    def error(tipo, valor, traza):
        """Registra la clase de excepción y presenta un aviso controlado; evita exponer detalles internos."""
        if isinstance(valor, api.ErrorAPI):
            messagebox.showerror("Comunicación SEFEL", str(valor), parent=ventana)
        else:
            # Registrar archivo y línea, no credenciales, argumentos ni datos del formulario.
            ubicaciones = " > ".join(f"{Path(f.filename).name}:{f.lineno} ({f.name})"
                                     for f in traceback.extract_tb(traza))
            logger.error("%s en %s", tipo.__name__, ubicaciones)
            messagebox.showerror("SEFEL", "Ocurrió un error inesperado. Si persiste, contacte al administrador.", parent=ventana)

    ventana.report_callback_exception = error

    codigo_salida = 0

    def cerrar(codigo=0):
        """Comprueba si el usuario desea descartar cambios, intenta liberar su sesión y cierra la ventana."""
        nonlocal codigo_salida
        if not confirmar_salida(ventana):
            return
        if os.environ.get("SEFEL_MODO_EQUIPO") == "compartido" and not messagebox.askyesno(
                "Equipo compartido", "Al cerrar esta aplicación, los demás computadores dejarán de acceder a los datos hasta que vuelva a abrir SEFEL. ¿Continuar?", parent=ventana):
            return
        codigo_salida = codigo
        try:
            api.logout()
        except api.ErrorAPI:
            pass
        finally:
            ventana.destroy()

    if os.environ.get("SEFEL_INICIO_AUTOMATICO") == "1":
        from configuracion_inicio import ABRIR_CONFIGURACION, ABRIR_RECUPERACION
        def configurar():
            if messagebox.askyesno("Configuración", "Se cerrará la sesión actual para cambiar la conexión. ¿Continuar?", parent=ventana):
                cerrar(ABRIR_CONFIGURACION)
        def recuperar():
            if api.ROL != "administrador" or os.environ.get("SEFEL_MODO_EQUIPO") == "remoto":
                return
            if messagebox.askyesno("Recuperación", "Se cerrará la sesión y se detendrá el servidor de esta instalación. ¿Continuar?", parent=ventana):
                cerrar(ABRIR_RECUPERACION)
        ventana._configurar_conexion = configurar
        ventana._recuperacion_local = recuperar if os.environ.get("SEFEL_MODO_EQUIPO") != "remoto" else None
    ventana.protocol("WM_DELETE_WINDOW", cerrar)
    LoginView(ventana)
    ventana.mainloop()
    return codigo_salida


if __name__ == "__main__":
    raise SystemExit(main())
