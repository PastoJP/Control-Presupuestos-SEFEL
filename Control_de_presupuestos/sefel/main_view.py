import tkinter as tk
from tkinter import ttk, messagebox
from .presentacion import moneda_cl, coincide_busqueda, error_consulta, restaurar_seleccion
from .cliente_api import ErrorAPI

from .styles import (
    COLOR_PRINCIPAL,
    COLOR_FONDO,
    COLOR_BLANCO,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_LINEA,
    FUENTE_TITULO,
    FUENTE_NORMAL,
    FUENTE_NORMAL_NEGRITA,
    FUENTE_ENTRADA
)

from .obra_form import ObraForm

from .cliente_api import (
    obtener_resumen_costos
)


# Vista o componente MainView del sistema.
class MainView:

    # Inicializamos los atributos y la configuración de la instancia.
    def __init__(self,ventana,usuario="Administración",rol="administrador"):
        self.ventana = ventana
        self.usuario = usuario
        self.rol = rol

        self.limpiar_ventana()
        self.crear_interfaz()
        from .sincronizacion import iniciar
        iniciar(self, lambda: self.filtrar_obras())

    # Limpiamos ventana.
    def limpiar_ventana(self):
        for widget in self.ventana.winfo_children():
            widget.destroy()

    # Creamos interfaz.
    def crear_interfaz(self):
        self.crear_barra_superior()
        self.crear_cuerpo()

    # Creamos barra superior.
    def crear_barra_superior(self):
        barra_superior = tk.Frame(
            self.ventana,
            bg=COLOR_PRINCIPAL,
            height=55
        )

        barra_superior.pack(fill="x")
        barra_superior.pack_propagate(False)

        # Creamos la etiqueta (titulo).
        titulo = tk.Label(
            barra_superior,
            text="SEFEL | Control de presupuestos y gastos",
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=("Arial", 13, "bold")
        )

        titulo.pack(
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

    # Creamos cuerpo.
    def crear_cuerpo(self):
        cuerpo = tk.Frame(
            self.ventana,
            bg=COLOR_FONDO
        )

        cuerpo.pack(
            fill="both",
            expand=True
        )

        self.crear_menu_lateral(cuerpo)
        self.crear_contenido_principal(cuerpo)

    # Creamos menu lateral.
    def crear_menu_lateral(self, cuerpo):

        # Creamos el contenedor (menu).
        menu = tk.Frame(
            cuerpo,
            bg=COLOR_BLANCO,
            width=170
        )

        menu.pack(
            side="left",
            fill="y"
        )

        menu.pack_propagate(False)

        # Creamos la etiqueta (titulo menu).
        titulo_menu = tk.Label(
            menu,
            text="MENÚ PRINCIPAL",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=("Arial", 8, "bold")
        )

        titulo_menu.pack(
            anchor="w",
            padx=20,
            pady=(20, 10)
        )


        # Define los módulos disponibles en el menú lateral.
        # Administración y Gerencia pueden acceder a las
        # mismas pantallas, pero cada módulo restringe sus
        # operaciones según el rol del usuario.
        #
        # Recursos permite acceder al catálogo centralizado
        # de materiales, mano de obra, equipos y herramientas.

        opciones = [
            ("Obras", None),
            ("Recursos", self.ir_recursos),
            ("Partidas", self.ir_partidas),
            ("APU", self.ir_apu),
            ("Presupuestos", self.ir_presupuestos),
            ("Cotizaciones", self.ir_cotizaciones),
            ("Gastos", self.ir_gastos),
            ("Comparar costos", self.ir_comparacion),
            ("Reportes", self.ir_reportes)
        ]


        for texto, comando in opciones:

            bg = "#F8E5E5" if texto == "Obras" else COLOR_BLANCO

            fuente = (
                FUENTE_NORMAL_NEGRITA
                if texto == "Obras"
                else FUENTE_NORMAL
            )

            # Creamos el botón (boton).
            boton = tk.Button(
                menu,
                text=texto,
                command=comando,
                bg=bg,
                fg=COLOR_TEXTO,
                activebackground="#F8E5E5",
                relief="flat",
                anchor="w",
                font=fuente,
                padx=20,
                pady=8
            )

            boton.pack(
                fill="x"
            )

        # Creamos el contenedor (espacio).
        espacio = tk.Frame(
            menu,
            bg=COLOR_BLANCO
        )

        espacio.pack(
            fill="both",
            expand=True
        )

        # Creamos el contenedor (linea).
        linea = tk.Frame(
            menu,
            bg=COLOR_LINEA,
            height=1
        )

        linea.pack(
            fill="x",
            padx=15
        )

        # Creamos la etiqueta (usuario).
        usuario = tk.Label(
            menu,
            text=f"Usuario: {self.usuario}",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=("Arial", 8)
        )

        usuario.pack(
            anchor="w",
            padx=20,
            pady=(10, 5)
        )

        # Botón que permite finalizar la sesión actual
        # desde la pantalla principal de Obras.
        #
        # Utilizamos tk.Button para mantener el mismo
        # diseño y funcionamiento que en los demás módulos.

        tk.Button(
            menu,
            text="Cerrar sesión",
            command=self.cerrar_sesion,
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            relief="flat",
            font=("Arial", 8, "bold"),
            cursor="hand2"
        ).pack(
            anchor="w",
            padx=15,
            pady=(0, 20)
        )

    # Creamos contenido principal.
    def crear_contenido_principal(self, cuerpo):
        contenido = tk.Frame(
            cuerpo,
            bg=COLOR_FONDO
        )

        contenido.pack(
            side="left",
            fill="both",
            expand=True,
            padx=30,
            pady=25
        )

        # Creamos la etiqueta (titulo).
        titulo = tk.Label(
            contenido,
            text="PANTALLA PRINCIPAL · OBRAS",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO,
            font=FUENTE_TITULO
        )

        titulo.pack(
            anchor="w"
        )

        # Creamos el contenedor (linea).
        linea = tk.Frame(
            contenido,
            bg=COLOR_LINEA,
            height=2
        )

        linea.pack(
            fill="x",
            pady=(8, 8)
        )

        # Creamos la etiqueta (subtitulo).
        subtitulo = tk.Label(
            contenido,
            text="Listado de obras registradas",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        )

        subtitulo.pack(
            anchor="w",
            pady=(0, 20)
        )

        # Indicadores reales del servidor, no datos de ejemplo.
        tarjetas = tk.Frame(contenido,bg=COLOR_FONDO)
        tarjetas.pack(fill="x",pady=(0,12))
        self.tarjetas_inicio = []
        for titulo in ("Obras registradas","Cotizaciones pendientes","Total presupuestado"):
            marco=tk.Frame(tarjetas,bg=COLOR_BLANCO,padx=12,pady=10)
            marco.pack(side="left",fill="both",expand=True,padx=(0,6))
            tk.Label(marco,text=titulo,bg=COLOR_BLANCO,fg=COLOR_TEXTO_SECUNDARIO).pack(anchor="w")
            valor=tk.Label(marco,text="—",bg=COLOR_BLANCO,fg=COLOR_PRINCIPAL,font=("Arial",16,"bold"))
            valor.pack(anchor="w")
            self.tarjetas_inicio.append(valor)
        self.crear_panel_obras(contenido)

    # Creamos panel obras.
    def crear_panel_obras(self, contenido):
        panel = tk.Frame(
            contenido,
            bg=COLOR_BLANCO,
            bd=1,
            relief="solid",
            padx=20,
            pady=20
        )

        panel.pack(
            fill="both",
            expand=True
        )

        # Creamos la etiqueta (label buscar).
        label_buscar = tk.Label(
            panel,
            text="Buscar obra",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        )

        label_buscar.pack(
            anchor="w"
        )

        # Creamos el contenedor (fila busqueda).
        fila_busqueda = tk.Frame(
            panel,
            bg=COLOR_BLANCO
        )

        fila_busqueda.pack(
            fill="x",
            pady=(5, 20)
        )

        # Creamos el campo de entrada (entrada busqueda).
        self.entrada_busqueda = tk.Entry(
            fila_busqueda,
            font=FUENTE_ENTRADA
        )

        from .interfaz_profesional import FILTROS
        self.entrada_busqueda.insert(0,FILTROS.get("obras",""))
        self.entrada_busqueda.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=5
        )

        # Asociamos el evento de la interfaz con su función de respuesta.
        self.entrada_busqueda.bind(
            "<KeyRelease>",
            self.filtrar_obras
        )

        # Creamos el botón (boton nueva obra).
        boton_nueva_obra = tk.Button(
            fila_busqueda,
            text="+ Nueva obra",
            command=self.abrir_nueva_obra,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            activebackground=COLOR_PRINCIPAL,
            activeforeground=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA,
            cursor="hand2",
            width=15
        )

        # Comprobamos el rol antes de continuar con la operación.
        if self.rol != "gerencia":
            boton_nueva_obra.pack(
                side="right",
                padx=(20, 0),
                ipady=5
            )

        columnas = (
            "obra",
            "presupuesto",
            "gastos",
            "accion"
        )

        # Creamos la tabla (tabla).
        self.tabla = ttk.Treeview(
            panel,
            columns=columnas,
            show="headings",
            height=12
        )

        self.tabla.heading(
            "obra",
            text="Obra"
        )

        self.tabla.heading(
            "presupuesto",
            text="Presupuesto inicial"
        )

        self.tabla.heading(
            "gastos",
            text="Gastos registrados"
        )

        self.tabla.heading(
            "accion",
            text="Código de obra"
        )

        self.tabla.column(
            "obra",
            width=220
        )

        self.tabla.column(
            "presupuesto",
            width=180,
            anchor="center"
        )

        self.tabla.column(
            "gastos",
            width=180,
            anchor="center"
        )

        self.tabla.column(
            "accion",
            width=120,
            anchor="center"
        )

        self.tabla.pack(
            fill="both",
            expand=True
        )

        # Doble clic sobre una obra para ver sus costos
        self.tabla.bind(
            "<Double-1>",
            self.ver_costos
        )

        # Creamos la etiqueta (mensaje).
        self.mensaje_obras = tk.Label(
            panel,
            text="Seleccione una obra y haga doble clic para consultar sus costos.",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=("Arial", 9)
        )

        self.mensaje_obras.pack(
            anchor="w",
            pady=(10, 0)
        )

        self.tabla.bind("<Return>", self.ver_costos)
        self.filtrar_obras()

    # Abrimos nueva obra.
    def abrir_nueva_obra(self):
        if self.rol != "administrador":
            return
        # Abre el asistente modal y actualiza el listado al guardar.
        from .asistente_view import Asistente
        Asistente(self.ventana, self.actualizar_tras_crear)

    def actualizar_tras_crear(self):
        # Quita la búsqueda anterior para que la obra recién creada sea visible.
        self.entrada_busqueda.delete(0, tk.END)
        return self.filtrar_obras()

    def cargar_obras(self, filtro=""):
        # Una sola consulta coherente reemplaza una petición por cada monto.
        try:
            obras = obtener_resumen_costos()
        except ErrorAPI as error:
            return error_consulta(self, "Obras", error)
        seleccion = self.tabla.selection()
        for registro in self.tabla.get_children():
            self.tabla.delete(registro)
        for obra_id, nombre, presupuesto, gastos in obras:
            codigo = f"OBR-{obra_id:06d}"
            if coincide_busqueda(filtro, nombre, codigo):
                self.tabla.insert("", "end", iid=str(obra_id), values=(
                    nombre, moneda_cl(presupuesto), moneda_cl(gastos), codigo))
        restaurar_seleccion(self.tabla, seleccion)
        self.mensaje_obras.config(text=(
            "Seleccione una obra y haga doble clic o presione Enter para consultar sus costos."
            if self.tabla.get_children() else
            "No hay obras que coincidan con la búsqueda." if filtro else
            "Todavía no hay obras registradas."
        ))
        if isinstance(getattr(self,"tarjetas_inicio",None),list):
            from . import cliente_api as api
            try:
                panel=api.obtener_panel_inicio()
                for etiqueta,valor in zip(self.tarjetas_inicio,(panel["obras"],panel["cotizaciones_pendientes"],moneda_cl(panel["monto_presupuestado"]))):
                    etiqueta.config(text=str(valor))
            except api.ErrorAPI:
                for etiqueta in self.tarjetas_inicio: etiqueta.config(text="—")
        return True

    # Filtramos obras.
    def filtrar_obras(self, event=None):

        # Recuperamos el valor ingresado en texto busqueda.
        texto_busqueda = self.entrada_busqueda.get()
        from .interfaz_profesional import FILTROS
        FILTROS["obras"]=texto_busqueda

        return self.cargar_obras(texto_busqueda)

    def ver_costos(self, event=None):

        seleccion = self.tabla.selection()

        # Comprobamos la condición requerida antes de continuar.
        if not seleccion:
            if event is None:
                messagebox.showwarning("Obras", "Seleccione una obra para consultar sus costos.")
            return

        item = self.tabla.item(
            seleccion[0]
        )

        valores = item["values"]

        # Comprobamos la condición requerida antes de continuar.
        if not valores:
            return

        obra_id = int(seleccion[0])

        from .compare_view import CompareView

        CompareView(
            self.ventana,
            self.usuario,
            rol=self.rol,
            obra_seleccionada=obra_id
        )


    def ir_recursos(self):
        """
        Abre la pantalla del maestro de recursos.

        Permite acceder al catálogo desde el menú lateral,
        conservando la sesión y los permisos del usuario.
        """

        # Importamos ResourcesView dentro de la función
        # para evitar dependencias circulares entre módulos.

        from .resources_view import ResourcesView

        # Enviamos la ventana actual para reutilizarla
        # sin abrir una nueva instancia de la aplicación.
        #
        # self.usuario conserva la identidad del usuario.
        # self.rol conserva sus permisos de acceso.
        # Esto evita que Gerencia obtenga permisos de
        # administrador al cambiar de pantalla.

        ResourcesView(
            self.ventana,
            self.usuario,
            self.rol
        )
    # Abrimos la vista de partidas.
    def ir_partidas(self):

        # Importamos la pantalla del maestro de partidas
        # dentro de la función para evitar importaciones
        # circulares entre los diferentes módulos.

        from .partidas_view import PartidasView

        # Abrimos el maestro de partidas conservando
        # la ventana principal, el usuario y su rol.
        # Esto evita que Gerencia obtenga permisos
        # de administrador durante la navegación.

        PartidasView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de presupuestos.
    def ir_presupuestos(self):
        from .budget_view import BudgetView

        BudgetView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de gastos.
    def ir_gastos(self):
        from .expenses_view import ExpensesView

        ExpensesView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de comparacion.
    def ir_comparacion(self):
        from .compare_view import CompareView

        CompareView(
            self.ventana,
            self.usuario,
            rol=self.rol
        )

    # ==================================================
    # CIERRE DE SESIÓN
    # ==================================================

    def cerrar_sesion(self):

        # Importamos la pantalla de inicio de sesión
        # dentro de la función para evitar dependencias
        # circulares entre los módulos.

        from .login import LoginView

        # Elimina los componentes gráficos de la pantalla
        # principal sin cerrar la aplicación ni eliminar
        # los datos almacenados en la base de datos.

        self.limpiar_ventana()

        # Regresa a la pantalla de inicio de sesión
        # para permitir el ingreso de otro usuario.

        from .cliente_api import logout, ErrorAPI
        # Controlamos las excepciones que puedan producirse durante la operación.
        try:
            logout()
        except ErrorAPI:
            pass
        LoginView(self.ventana)

    # ==================================================
    # NAVEGACIÓN AL MÓDULO APU
    # ==================================================

    def ir_apu(self):

        # Importamos APUView dentro del método para
        # evitar importaciones circulares entre módulos.

        from .apu_view import APUView

        # Abre el módulo de análisis de precios unitarios
        # utilizando la misma ventana de la aplicación.
        #
        # Conservamos el usuario y su rol original
        # para mantener los permisos de Administración
        # o Gerencia durante la navegación.

        APUView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Permite acceder al centro de reportes desde
    # cualquier módulo, conservando la sesión actual.
    def ir_reportes(self):

        from .reportes_view import ReportesView

        ReportesView(
            self.ventana,
            self.usuario,
            self.rol
        )


    def ir_cotizaciones(self):
        from .cotizaciones_view import CotizacionesView
        CotizacionesView(self.ventana, self.usuario, self.rol)
