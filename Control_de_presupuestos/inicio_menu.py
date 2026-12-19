"""Selector gráfico previo al inicio de sesión de SEFEL.

Conserva los ejecutables de inicio comprobados, no realiza migraciones,
no modifica permisos y no accede a los datos de las obras.
"""
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
from procesos_gui import abrir_python

ROOT = Path(__file__).resolve().parent
ROJO = "#C62828"
ROJO_OSCURO = "#A51F1F"
FONDO = "#F4F5F7"
TEXTO = "#20252C"
SECUNDARIO = "#565F6B"
BORDE = "#DDE1E6"


def ejecutar_accion(raiz, modo):
    """Abre un único modo gráfico y devuelve su proceso para seguir su ciclo."""
    if modo not in ("servidor", "cliente", "red", "respaldos"):
        raise ValueError("Modo de inicio desconocido.")
    return abrir_python(raiz, "inicio_modo_gui.py", (modo,), registro="inicio_gui.log")


def main(raiz=ROOT):
    """Ventana previa al acceso. Solo el hilo principal manipula Tkinter."""
    ventana = tk.Tk()
    ventana.title("SEFEL | Inicio")
    ventana.configure(bg=FONDO)
    ventana.minsize(650, 550)
    ancho, alto = 760, 575
    x = max(0, (ventana.winfo_screenwidth() - ancho) // 2)
    y = max(0, (ventana.winfo_screenheight() - alto) // 2)
    ventana.geometry(f"{ancho}x{alto}+{x}+{y}")

    cabecera = tk.Frame(ventana, bg=ROJO, padx=30, pady=20)
    cabecera.pack(fill="x")
    tk.Label(cabecera, text="SEFEL", font=("Segoe UI", 26, "bold"),
             bg=ROJO, fg="white").pack(anchor="w")
    tk.Label(cabecera, text="Control de presupuestos y gastos",
             font=("Segoe UI", 11), bg=ROJO, fg="white").pack(anchor="w")

    cuerpo = tk.Frame(ventana, bg=FONDO, padx=26, pady=14)
    tk.Label(cuerpo, text="¿Cómo deseas iniciar SEFEL?",
             font=("Segoe UI", 16, "bold"), bg=FONDO, fg=TEXTO).pack(anchor="w", pady=(0, 10))

    ocupado = False
    controles = []
    estado = tk.StringVar(value="Selecciona una opción para continuar.")

    def abrir(modo):
        nonlocal ocupado
        if ocupado:
            return
        ocupado = True
        for control in controles:
            control.configure(state="disabled")
        estado.set("Preparando…")

        def regresar(codigo):
            nonlocal ocupado
            ocupado = False
            for control in controles:
                control.configure(state="normal")
            ventana.deiconify()
            ventana.lift()
            if codigo:
                estado.set("La ventana terminó con un error. Revise inicio_gui.log.")
                messagebox.showerror("SEFEL", "No se completó la operación. Consulte inicio_gui.log.", parent=ventana)
            else:
                estado.set("Selecciona una opción para continuar.")

        try:
            proceso = ejecutar_accion(raiz, modo)
        except (OSError, RuntimeError, ValueError) as error:
            ocupado = False
            for control in controles:
                control.configure(state="normal")
            estado.set("No se pudo abrir la ventana.")
            messagebox.showerror("SEFEL", str(error), parent=ventana)
            return
        # No se destruye el menú: vuelve al finalizar el modo, incluso si falla.
        ventana.withdraw()

        def revisar():
            codigo = proceso.poll()
            if codigo is None:
                ventana.after(200, revisar)
            else:
                regresar(codigo)

        ventana.after(200, revisar)

    def cerrar():
        if ocupado:
            messagebox.showinfo("SEFEL", "Espera a que termine la comprobación de inicio.", parent=ventana)
        else:
            ventana.destroy()

    def tarjeta(titulo, ayuda, accion, modo, principal=False, red=False):
        marco = tk.Frame(cuerpo, bg="white", highlightbackground=BORDE,
                         highlightthickness=1, bd=0)
        marco.pack(fill="x", pady=(0, 9))
        tk.Frame(marco, bg=ROJO if principal else "#C6CBD2", width=4).pack(side="left", fill="y")
        contenido = tk.Frame(marco, bg="white", padx=15, pady=10)
        contenido.pack(side="left", fill="both", expand=True)
        tk.Label(contenido, text=titulo, font=("Segoe UI", 13, "bold"), bg="white",
                 fg=TEXTO).pack(anchor="w")
        tk.Label(contenido, text=ayuda, font=("Segoe UI", 10), bg="white",
                 fg=SECUNDARIO, wraplength=405, justify="left").pack(anchor="w")
        if red:
            enlace = tk.Button(contenido, text="Configurar servidor en red",
                               font=("Segoe UI", 9), fg=ROJO_OSCURO, bg="white",
                               activebackground="#FCE8E8", activeforeground=ROJO_OSCURO,
                               bd=0, relief="flat", cursor="hand2", anchor="w", padx=0, pady=0,
                               command=lambda: abrir("red"))
            enlace.pack(anchor="w", pady=(3, 0))
            controles.append(enlace)
        boton = tk.Button(marco, text=accion, width=13, font=("Segoe UI", 10, "bold"),
                          bg=ROJO if principal else "#E9EDF2",
                          fg="white" if principal else TEXTO,
                          activebackground=ROJO_OSCURO if principal else "#DCE2E9",
                          activeforeground="white" if principal else TEXTO,
                          disabledforeground="#999999", bd=0, relief="flat",
                          cursor="hand2", pady=8, command=lambda: abrir(modo))
        boton.pack(side="right", padx=15, pady=10)
        controles.append(boton)

    tarjeta("SEFEL Servidor", "Inicia los servicios de este equipo y después abre el acceso.",
            "Iniciar", "servidor", principal=True, red=True)
    tarjeta("SEFEL Cliente", "Conéctate a un servidor existente, local o de la red.",
            "Conectar", "cliente")
    tarjeta("Respaldos y recuperación", "Crear, verificar o restaurar copias de seguridad.",
            "Abrir", "respaldos")

    pie = tk.Frame(ventana, bg=FONDO, padx=26, pady=10)
    pie.pack(side="bottom", fill="x")
    cuerpo.pack(fill="both", expand=True)
    tk.Label(pie, textvariable=estado, bg=FONDO, fg=SECUNDARIO,
             font=("Segoe UI", 9), wraplength=490, justify="left").pack(side="left", fill="x", expand=True)
    tk.Button(pie, text="Cerrar", width=10, relief="flat", bd=0, bg="#E9EDF2",
              fg=TEXTO, font=("Segoe UI", 10), command=cerrar).pack(side="right")
    ventana.protocol("WM_DELETE_WINDOW", cerrar)
    ventana.mainloop()


if __name__ == "__main__":
    main()
