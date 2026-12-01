import tkinter as tk
from tkinter import messagebox
from sefel.login import LoginView
from sefel.cliente_api import ErrorAPI

def main():
    ventana=tk.Tk()
    def error(tipo, valor, traza):
        if isinstance(valor,ErrorAPI): messagebox.showerror("Comunicación SEFEL",str(valor))
        else: ventana._report_exception_original(tipo,valor,traza)
    ventana._report_exception_original=ventana.report_callback_exception
    ventana.report_callback_exception=error
    LoginView(ventana)
    ventana.mainloop()

if __name__ == "__main__": main()
