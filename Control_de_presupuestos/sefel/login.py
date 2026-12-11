from .main_view import MainView

import tkinter as tk

from . import cliente_api as api

from .styles import (
    COLOR_PRINCIPAL,
    COLOR_PRINCIPAL_ACTIVO,
    COLOR_FONDO,
    COLOR_BLANCO,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_LINEA,
    FUENTE_TITULO,
    FUENTE_SUBTITULO,
    FUENTE_NORMAL,
    FUENTE_NORMAL_NEGRITA,
    FUENTE_ENTRADA
)


# Vista o componente LoginView del sistema.
class LoginView:

    # Inicializamos los atributos y la configuración de la instancia.
    def __init__(self, ventana):
        self.ventana = ventana

        self.intentos_fallidos = 0
        self.bloqueado = False

        self.ventana.title(
            "SEFEL - Control de presupuestos y gastos"
        )

        self.ventana.geometry("1000x650")
        self.ventana.configure(bg=COLOR_FONDO)

        self.crear_interfaz()

    # Creamos interfaz.
    def crear_interfaz(self):
        self.crear_barra_superior()
        self.crear_contenido()

    # Creamos barra superior.
    def crear_barra_superior(self):

        # Creamos el contenedor (barra superior).
        barra_superior = tk.Frame(
            self.ventana,
            bg=COLOR_PRINCIPAL,
            height=55
        )

        barra_superior.pack(fill="x")
        barra_superior.pack_propagate(False)

        # Creamos la etiqueta (titulo sefel).
        titulo_sefel = tk.Label(
            barra_superior,
            text="SEFEL | Control de presupuestos y gastos",
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=("Arial", 13, "bold")
        )

        titulo_sefel.pack(
            side="left",
            padx=25
        )

        # Creamos la etiqueta (texto app).
        texto_app = tk.Label(
            barra_superior,
            text="Aplicación de escritorio",
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=("Arial", 9)
        )

        texto_app.pack(
            side="right",
            padx=25
        )

    # Creamos contenido.
    def crear_contenido(self):

        # Creamos el contenedor (contenido).
        contenido = tk.Frame(
            self.ventana,
            bg=COLOR_FONDO
        )

        contenido.pack(
            fill="both",
            expand=True,
            padx=40,
            pady=30
        )

        # Creamos la etiqueta (titulo).
        titulo = tk.Label(
            contenido,
            text="CONTROL DE ACCESO",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO,
            font=FUENTE_TITULO
        )

        titulo.pack(anchor="w")

        # Creamos el contenedor (linea).
        linea = tk.Frame(
            contenido,
            bg=COLOR_LINEA,
            height=2
        )

        linea.pack(
            fill="x",
            pady=(8, 25)
        )

        # Creamos la etiqueta (subtitulo).
        subtitulo = tk.Label(
            contenido,
            text="Ingreso al sistema de SEFEL",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_SUBTITULO
        )

        subtitulo.pack(
            anchor="w",
            padx=20
        )

        self.crear_formulario(contenido)

        # Creamos la etiqueta (mensaje inferior).
        mensaje_inferior = tk.Label(
            contenido,
            text="Solo el personal autorizado puede acceder a la información.",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=("Arial", 9)
        )

        mensaje_inferior.pack()

    # Creamos formulario.
    def crear_formulario(self, contenido):

        # Creamos el contenedor (tarjeta).
        tarjeta = tk.Frame(
            contenido,
            bg=COLOR_BLANCO,
            bd=1,
            relief="solid",
            padx=35,
            pady=30
        )

        tarjeta.pack(pady=15)

        # Creamos la etiqueta (titulo login).
        titulo_login = tk.Label(
            tarjeta,
            text="Inicio de sesión",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_TITULO
        )

        titulo_login.pack()

        # Creamos la etiqueta (descripcion).
        descripcion = tk.Label(
            tarjeta,
            text="Ingrese sus credenciales para continuar",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        )

        descripcion.pack(
            pady=(5, 20)
        )

        # Creamos la etiqueta (label usuario).
        label_usuario = tk.Label(
            tarjeta,
            text="Usuario",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        )

        label_usuario.pack(anchor="w")

        # Creamos el campo de entrada (entrada usuario).
        self.entrada_usuario = tk.Entry(
            tarjeta,
            width=35,
            font=FUENTE_ENTRADA
        )

        self.entrada_usuario.pack(
            ipady=6,
            pady=(5, 15)
        )

        # Creamos la etiqueta (label contrasena).
        label_contrasena = tk.Label(
            tarjeta,
            text="Contraseña",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        )

        label_contrasena.pack(anchor="w")

        # Creamos el campo de entrada (entrada contrasena).
        self.entrada_contrasena = tk.Entry(
            tarjeta,
            width=35,
            font=FUENTE_ENTRADA,
            show="*"
        )

        self.entrada_contrasena.pack(
            ipady=6,
            pady=(5, 10)
        )

        # Creamos la etiqueta (label mensaje).
        self.label_mensaje = tk.Label(
            tarjeta,
            text="",
            bg=COLOR_BLANCO,
            fg="red",
            font=("Arial", 9)
        )

        self.label_mensaje.pack(
            pady=(0, 10)
        )

        # Creamos el botón (boton ingresar).
        boton_ingresar = tk.Button(
            tarjeta,
            text="Ingresar al sistema",
            command=self.iniciar_sesion,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            activebackground=COLOR_PRINCIPAL_ACTIVO,
            activeforeground=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA,
            width=22,
            cursor="hand2"
        )

        boton_ingresar.pack(ipady=6)

        # Asociamos el evento de la interfaz con su función de respuesta.
        self.entrada_contrasena.bind(
            "<Return>",
            lambda event: self.iniciar_sesion()
        )

    # Validamos los campos y solicitamos el acceso al servidor.
    def iniciar_sesion(self):
        usuario=self.entrada_usuario.get().strip()
        clave=self.entrada_contrasena.get()
        # Comprobamos la condición requerida antes de continuar.
        if not usuario or not clave:
            self.label_mensaje.config(text="Debe ingresar usuario y contraseña.")
            return
        # Controlamos las excepciones que puedan producirse durante la operación.
        try:
            rol=api.login(usuario,clave)
        except api.ErrorAPI as error:
            self.label_mensaje.config(text=str(error))
            self.entrada_contrasena.delete(0,tk.END)
            return
        MainView(self.ventana,usuario=usuario,rol=rol)
