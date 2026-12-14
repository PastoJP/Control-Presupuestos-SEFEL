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


# Pantalla de autenticación; el servidor decide si las credenciales y la sesión son válidas.
class LoginView:

    # Configura la ventana principal y crea los controles de acceso.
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

    # Organiza encabezado y contenido del formulario.
    def crear_interfaz(self):
        self.crear_barra_superior()
        self.crear_contenido()

    # Construye la franja corporativa con el título del sistema.
    def crear_barra_superior(self):

        barra_superior = tk.Frame(
            self.ventana,
            bg=COLOR_PRINCIPAL,
            height=55
        )

        barra_superior.pack(fill="x")
        barra_superior.pack_propagate(False)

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

    # Crea el contenedor, textos de orientación y formulario de acceso.
    def crear_contenido(self):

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

        titulo = tk.Label(
            contenido,
            text="CONTROL DE ACCESO",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO,
            font=FUENTE_TITULO
        )

        titulo.pack(anchor="w")

        linea = tk.Frame(
            contenido,
            bg=COLOR_LINEA,
            height=2
        )

        linea.pack(
            fill="x",
            pady=(8, 25)
        )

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

        mensaje_inferior = tk.Label(
            contenido,
            text="Solo el personal autorizado puede acceder a la información.",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=("Arial", 9)
        )

        mensaje_inferior.pack()

    # Construye las entradas de usuario y contraseña, oculta visualmente la clave y enlaza el botón y Enter.
    def crear_formulario(self, contenido):

        tarjeta = tk.Frame(
            contenido,
            bg=COLOR_BLANCO,
            bd=1,
            relief="solid",
            padx=35,
            pady=30
        )

        tarjeta.pack(pady=15)

        titulo_login = tk.Label(
            tarjeta,
            text="Inicio de sesión",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_TITULO
        )

        titulo_login.pack()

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

        label_usuario = tk.Label(
            tarjeta,
            text="Usuario",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        )

        label_usuario.pack(anchor="w")

        self.entrada_usuario = tk.Entry(
            tarjeta,
            width=35,
            font=FUENTE_ENTRADA
        )

        self.entrada_usuario.pack(
            ipady=6,
            pady=(5, 15)
        )

        label_contrasena = tk.Label(
            tarjeta,
            text="Contraseña",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        )

        label_contrasena.pack(anchor="w")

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

        self.entrada_contrasena.bind(
            "<Return>",
            lambda event: self.iniciar_sesion()
        )

    # Envía credenciales a la API; si falla muestra el mensaje y limpia ambos campos, si tiene éxito abre la vista principal con el rol recibido.
    def iniciar_sesion(self):
        # Leer el usuario sin espacios exteriores y conservar la contraseña tal como se escribió.
        usuario=self.entrada_usuario.get().strip()
        clave=self.entrada_contrasena.get()
        try:
            # Delegar la autenticación al servidor; la interfaz no verifica hashes localmente.
            rol=api.login(usuario,clave)
        except api.ErrorAPI as error:
            self.label_mensaje.config(text=str(error))
            import re, time
            # Extraer el plazo del mensaje del servidor para mostrar una cuenta regresiva.
            segundos = re.search(r"(\d+) segundos", str(error))
            if segundos and "bloqueado" in str(error):
                # Usar un reloj monotónico para que los cambios de hora del equipo no alteren el contador.
                fin = time.monotonic() + int(segundos.group(1))
                # Actualiza el contador visual usando tiempo monotónico y after, sin bloquear el bucle gráfico. No decide el bloqueo del servidor.
                def cuenta():
                    import math
                    if not self.label_mensaje.winfo_exists(): return
                    restante = max(0, math.ceil(fin-time.monotonic()))
                    self.label_mensaje.config(text=f"Acceso bloqueado: {restante} segundos" if restante else "Puede volver a intentar.")
                    if restante: self.ventana.after(250, cuenta)
                cuenta()
            # Limpiar ambas credenciales tras un acceso rechazado.
            self.entrada_usuario.delete(0, tk.END)
            self.entrada_contrasena.delete(0, tk.END)
            self.entrada_usuario.focus_set()
            return
        MainView(self.ventana,usuario=usuario,rol=rol)
