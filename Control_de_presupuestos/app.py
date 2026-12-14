import tkinter as tk
from tkinter import messagebox
from sefel.login import LoginView
from sefel.cliente_api import ErrorAPI

# Iniciamos el punto de entrada de la aplicación.
# Encapsula la operación de main dentro de app para separar esta responsabilidad del resto del flujo.
def main():
    ventana=tk.Tk()
    # Gestionamos las excepciones producidas por los eventos de la interfaz.
    def error(tipo, valor, traza):
        if isinstance(valor,ErrorAPI): messagebox.showerror("Comunicación SEFEL",str(valor))
        else: ventana._report_exception_original(tipo,valor,traza)
    ventana._report_exception_original=ventana.report_callback_exception
    ventana.report_callback_exception=error
    # Revoca la sesión al cerrar la ventana principal.
    from sefel import cliente_api as api
    def cerrar():
        try: api.logout()
        except ErrorAPI: pass
        ventana.destroy()
    ventana.protocol("WM_DELETE_WINDOW", cerrar)
    LoginView(ventana)
    ventana.mainloop()

# Ejecutamos el programa únicamente cuando se inicia este archivo directamente.
if __name__ == "__main__": main()
