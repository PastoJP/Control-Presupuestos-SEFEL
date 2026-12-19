from .configuracion import VERSION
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


class LoginView:

    def __init__(self, ventana):
        """Limpia el contexto de la sesión anterior y construye una pantalla de acceso nueva."""
        self.ventana = ventana

        self.bloqueado = False
        self._procesando = False
        self.ventana.config(menu="")
        self.ventana._vista_sefel = None
        from .interfaz_profesional import FILTROS
        FILTROS.clear()
        self._temporizador = None

        self.ventana.title(
            "SEFEL - Control de presupuestos y gastos"
        )

        self.ventana.geometry("1000x650")
        self.ventana.configure(bg=COLOR_FONDO)

        self.crear_interfaz()

    def crear_interfaz(self):
        """Organiza el acceso gráfico con el estilo corporativo de SEFEL."""
        self.crear_barra_superior()
        self.crear_contenido()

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
            text="Aplicación de escritorio · v"+VERSION,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=("Arial", 9)
        )

        texto_app.pack(
            side="right",
            padx=25
        )

    def crear_contenido(self):

        """Construye los campos de usuario y contraseña y sus controles de interacción."""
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
        configurar = getattr(self.ventana, "_configurar_conexion", None)
        if configurar:
            tk.Button(contenido, text="Configuración de conexión", command=configurar,
                      bg=COLOR_FONDO, fg=COLOR_TEXTO_SECUNDARIO, relief="flat",
                      cursor="hand2", font=FUENTE_NORMAL).pack(pady=(5, 0))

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

        self.mostrar_clave=tk.BooleanVar(value=False)
        tk.Checkbutton(tarjeta,text="Mostrar contraseña",variable=self.mostrar_clave,
                       command=lambda:self.entrada_contrasena.config(show="" if self.mostrar_clave.get() else "*"),
                       bg=COLOR_BLANCO,activebackground=COLOR_BLANCO).pack(anchor="w",pady=(0,6))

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

        self.boton_ingresar = tk.Button(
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

        self.boton_ingresar.pack(ipady=6)
        self.entrada_usuario.bind("<Return>", lambda event: self.entrada_contrasena.focus_set())
        self.entrada_usuario.focus_set()
        self.label_mensaje.bind("<Destroy>", self.cancelar_temporizador, add="+")

        self.entrada_contrasena.bind(
            "<Return>",
            lambda event: self.iniciar_sesion()
        )

    def cancelar_temporizador(self, event=None):
        if self._temporizador is not None:
            try:
                self.ventana.after_cancel(self._temporizador)
            except tk.TclError:
                pass
            self._temporizador = None

    def iniciar_cuenta_regresiva(self, segundos, intentos=None, max_intentos=None):
        """Un único temporizador local; el servidor decide el bloqueo real."""
        import time
        import math
        self.cancelar_temporizador()
        fin = time.monotonic() + segundos
        self.bloqueado = True
        self.boton_ingresar.config(state="disabled")
        progreso = ""
        if type(intentos) is int and type(max_intentos) is int and 0 < intentos <= max_intentos:
            progreso = f"Intento {intentos} de {max_intentos}.\n"

        def cuenta():
            self._temporizador = None
            if not self.label_mensaje.winfo_exists():
                return
            restante = max(0, math.ceil(fin - time.monotonic()))
            if restante:
                self.label_mensaje.config(text=f"{progreso}Acceso bloqueado: {restante} segundos")
                self._temporizador = self.ventana.after(250, cuenta)
            else:
                self.bloqueado = False
                self.boton_ingresar.config(state="normal")
                self.label_mensaje.config(text="Puede volver a intentar.")

        cuenta()

    def iniciar_sesion(self):
        """Envía las credenciales al servidor, muestra intentos y conserva el bloqueo indicado por la API."""
        if self.bloqueado or getattr(self, "_procesando", False):
            return
        usuario = self.entrada_usuario.get().strip()
        clave = self.entrada_contrasena.get()
        self._procesando = True
        self.boton_ingresar.config(state="disabled")
        self.label_mensaje.config(text="Verificando credenciales…",wraplength=370)
        if isinstance(self.ventana,tk.Misc):
            self.ventana.update_idletasks()
        try:
            rol = api.login(usuario, clave)
        except api.ErrorAPI as error:
            self.label_mensaje.config(text=("Actualice el servidor a SEFEL "+VERSION+"." if error.estado == 428 else str(error)), wraplength=370)
            # Limpiar ambas credenciales tras un acceso rechazado.
            self.entrada_usuario.delete(0, tk.END)
            self.entrada_contrasena.delete(0, tk.END)
            if hasattr(self,"mostrar_clave"):
                self.mostrar_clave.set(False)
                self.entrada_contrasena.config(show="*")
            self.entrada_usuario.focus_set()
            if error.estado == 429:
                # El servidor informa el tiempo restante y el contador real.
                segundos = error.detalles.get("segundos_bloqueo")
                if type(segundos) is not int or segundos <= 0:
                    # Compatibilidad con un servidor anterior.
                    import re
                    coincidencia = re.search(r"(\d+) segundos", str(error))
                    segundos = int(coincidencia.group(1)) if coincidencia else 0
                if segundos > 0:
                    self.iniciar_cuenta_regresiva(
                        segundos, error.detalles.get("intentos"),
                        error.detalles.get("max_intentos")
                    )
            return
        finally:
            self._procesando = False
            if not self.bloqueado:
                self.boton_ingresar.config(state="normal")
        self.cancelar_temporizador()
        MainView(self.ventana, usuario=usuario, rol=rol)

