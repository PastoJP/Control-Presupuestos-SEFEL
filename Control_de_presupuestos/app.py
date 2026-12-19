"""Punto de entrada de la aplicación de escritorio SEFEL."""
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

    def cerrar():
        """Comprueba si el usuario desea descartar cambios, intenta liberar su sesión y cierra la ventana."""
        if not confirmar_salida(ventana):
            return
        try:
            api.logout()
        except api.ErrorAPI:
            pass
        finally:
            ventana.destroy()

    ventana.protocol("WM_DELETE_WINDOW", cerrar)
    LoginView(ventana)
    ventana.mainloop()


if __name__ == "__main__":
    main()
