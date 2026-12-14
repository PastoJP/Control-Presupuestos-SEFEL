import tkinter as tk
from tkinter import messagebox

from .styles import (
    COLOR_PRINCIPAL,
    COLOR_BLANCO,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
    FUENTE_NORMAL,
    FUENTE_NORMAL_NEGRITA,
    FUENTE_ENTRADA
)

from .cliente_api import agregar_obra


# Vista o componente ObraForm del sistema.
# Agrupa el estado y las operaciones de ObraForm dentro del módulo obra_form.
class ObraForm:

    # Inicializamos los atributos y la configuración de la instancia.
    def __init__(self, ventana_principal, usuario, al_guardar):
        self.ventana_principal = ventana_principal
        self.usuario = usuario
        self.al_guardar = al_guardar

        # Creamos la ventana secundaria (ventana).
        self.ventana = tk.Toplevel()
        self.ventana.title("Registrar obra")
        self.ventana.geometry("450x320")
        self.ventana.resizable(False, False)

        self.crear_interfaz()

    # Creamos interfaz.
    # Construye o inicializa interfaz; concentra esta tarea para reutilizarla desde el flujo principal.
    def crear_interfaz(self):

        # Creamos el contenedor (contenedor).
        contenedor = tk.Frame(
            self.ventana,
            bg=COLOR_BLANCO,
            padx=25,
            pady=25
        )

        contenedor.pack(
            fill="both",
            expand=True
        )

        tk.Label(
            contenedor,
            text="Registrar nueva obra",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=("Arial", 15, "bold")
        ).pack(anchor="w")

        tk.Label(
            contenedor,
            text="Ingrese los datos básicos de la obra.",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        ).pack(
            anchor="w",
            pady=(5, 20)
        )

        tk.Label(
            contenedor,
            text="Nombre de la obra",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).pack(anchor="w")

        # Creamos el campo de entrada (entrada nombre).
        self.entrada_nombre = tk.Entry(
            contenedor,
            font=FUENTE_ENTRADA
        )

        self.entrada_nombre.pack(
            fill="x",
            ipady=5,
            pady=(5, 15)
        )

        tk.Label(
            contenedor,
            text="Descripción",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).pack(anchor="w")

        # Creamos el campo de entrada (entrada descripcion).
        self.entrada_descripcion = tk.Entry(
            contenedor,
            font=FUENTE_ENTRADA
        )

        self.entrada_descripcion.pack(
            fill="x",
            ipady=5,
            pady=(5, 20)
        )

        # Creamos el contenedor (botones).
        botones = tk.Frame(
            contenedor,
            bg=COLOR_BLANCO
        )

        botones.pack(
            fill="x"
        )

        tk.Button(
            botones,
            text="Cancelar",
            command=self.ventana.destroy,
            width=12
        ).pack(
            side="right",
            padx=(10, 0)
        )

        tk.Button(
            botones,
            text="Guardar obra",
            command=self.guardar,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA,
            width=14
        ).pack(
            side="right"
        )

    # Procesamos los datos y ejecutamos el guardado correspondiente.
    # Encapsula la operación de guardar dentro de obra_form para separar esta responsabilidad del resto del flujo.
    def guardar(self):

        nombre = self.entrada_nombre.get().strip()
        descripcion = self.entrada_descripcion.get().strip()

        # Comprobamos la condición requerida antes de continuar.
        if nombre == "":
            messagebox.showerror(
                "Dato requerido",
                "Debe ingresar el nombre de la obra."
            )
            return

        agregar_obra(
            nombre,
            descripcion
        )

        # Informamos al usuario del resultado de la operación.
        messagebox.showinfo(
            "Obra registrada",
            "La obra se guardó correctamente."
        )

        self.ventana.destroy()

        if self.al_guardar:
            self.al_guardar()