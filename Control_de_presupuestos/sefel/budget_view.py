import tkinter as tk
from tkinter import ttk, messagebox

# Permite controlar los errores relacionados
# con las consultas y registros de SQLite.
import sqlite3

# Permite validar cantidades y resultados numéricos,
# rechazando valores infinitos o indefinidos.
import math

from .styles import (
    COLOR_PRINCIPAL_ACTIVO,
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

# Importa las funciones necesarias para consultar
# obras, registrar presupuestos y calcular sus costos.

from .cliente_api import (
    obtener_obras,
    obtener_partidas_presupuestables,
    agregar_presupuesto_apu,
    obtener_presupuestos_detallados
)

# Vista o componente BudgetView del sistema.
# Agrupa el estado y las operaciones de BudgetView dentro del módulo budget_view.
class BudgetView:

    # Inicializamos los atributos y la configuración de la instancia.
    def __init__(self,ventana,usuario,rol="administrador"):
        self.ventana = ventana
        self.usuario = usuario
        self.rol = rol
        # Almacena las obras recuperadas desde SQLite.
        # Permite relacionar la selección del usuario
        # con el identificador real de cada obra.
        self.obras = []
        # Almacena las partidas que tienen un APU válido.
        # Cada registro contiene su identificador, código,
        # nombre, unidad de medida y costo unitario.
        self.partidas = []

        self.limpiar()
        self.crear_interfaz()
        from .sincronizacion import iniciar
        iniciar(self, lambda: self.cargar_presupuestos())

    # Encapsula la operación de limpiar dentro de budget_view para separar esta responsabilidad del resto del flujo.
    def limpiar(self):
        for widget in self.ventana.winfo_children():
            widget.destroy()

    # Creamos interfaz.
    # Construye o inicializa interfaz; concentra esta tarea para reutilizarla desde el flujo principal.
    def crear_interfaz(self):
        self.crear_barra_superior()

        # Barra de acciones del módulo de presupuestos.
        # Permite acceder a cotizaciones sin modificar
        # las opciones del menú lateral.

        barra_acciones = tk.Frame(
            self.ventana,
            bg=COLOR_FONDO
        )

        barra_acciones.pack(
            fill="x",
            padx=20,
            pady=8
        )

        tk.Button(
            barra_acciones,
            text="Cotizaciones",
            command=self.ir_cotizaciones,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            activebackground=COLOR_PRINCIPAL_ACTIVO,
            activeforeground=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA,
            relief="flat",
            cursor="hand2",
            padx=20,
            pady=8
        ).pack(side="right")

        # Creamos el contenedor (cuerpo).
        cuerpo = tk.Frame(
            self.ventana,
            bg=COLOR_FONDO
        )

        cuerpo.pack(
            fill="both",
            expand=True
        )

        self.crear_menu(cuerpo)
        self.crear_contenido(cuerpo)

    # Creamos barra superior.
    # Construye o inicializa barra superior; concentra esta tarea para reutilizarla desde el flujo principal.
    def crear_barra_superior(self):
        barra = tk.Frame(
            self.ventana,
            bg=COLOR_PRINCIPAL,
            height=55
        )

        barra.pack(fill="x")
        barra.pack_propagate(False)

        tk.Label(
            barra,
            text="SEFEL | Control de presupuestos y gastos",
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=("Arial", 13, "bold")
        ).pack(
            side="left",
            padx=25
        )

        tk.Label(
            barra,
            text="Aplicación de escritorio",
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=("Arial", 9)
        ).pack(
            side="right",
            padx=25
        )

    # Creamos menu.
    # Construye o inicializa menu; concentra esta tarea para reutilizarla desde el flujo principal.
    def crear_menu(self, cuerpo):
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

        tk.Label(
            menu,
            text="MENÚ PRINCIPAL",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=("Arial", 8, "bold")
        ).pack(
            anchor="w",
            padx=20,
            pady=(20, 10)
        )


        # Define las opciones de navegación del menú lateral.
        # Cada opción contiene el nombre del módulo y la
        # función que permite acceder a su pantalla.
        #
        # Se incorpora Recursos para mantener disponible
        # el catálogo desde el módulo de Presupuestos.

        opciones = [
            ("Obras", self.ir_obras),
            ("Recursos", self.ir_recursos),
            ("Partidas", self.ir_partidas),
            ("APU", self.ir_apu),
            ("Presupuestos", None),
            ("Gastos", self.ir_gastos),
            ("Comparar costos", self.ir_comparacion),
            ("Reportes", self.ir_reportes)
        ]

        for texto, comando in opciones:
            seleccionado = texto == "Presupuestos"

            tk.Button(
                menu,
                text=texto,
                command=comando,
                bg="#F8E5E5" if seleccionado else COLOR_BLANCO,
                fg=COLOR_TEXTO,
                relief="flat",
                anchor="w",
                padx=20,
                pady=8,
                font=FUENTE_NORMAL_NEGRITA if seleccionado else FUENTE_NORMAL
            ).pack(fill="x")

        # ==================================================
        # INFORMACIÓN DEL USUARIO Y CIERRE DE SESIÓN
        # ==================================================

        # Crea un espacio expandible que mantiene los datos
        # del usuario en la parte inferior del menú lateral.

        tk.Frame(
            menu,
            bg=COLOR_BLANCO
        ).pack(fill="both", expand=True)

        # Línea divisoria que separa las opciones
        # de navegación de la información de la sesión.

        tk.Frame(
            menu,
            bg=COLOR_LINEA,
            height=1
        ).pack(fill="x", padx=15)

        # Muestra el nombre del usuario conectado
        # para identificar quién está utilizando el sistema.

        tk.Label(
            menu,
            text=f"Usuario: {self.usuario}",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=("Arial", 8)
        ).pack(
            anchor="w",
            padx=20,
            pady=(10, 5)
        )

        # Botón que permite finalizar la sesión actual
        # desde el módulo de Presupuestos sin necesidad
        # de regresar a la pantalla de Obras.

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

    # Creamos contenido.
    # Construye o inicializa contenido; concentra esta tarea para reutilizarla desde el flujo principal.
    def crear_contenido(self, cuerpo):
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

        tk.Label(
            contenido,
            text="PRESUPUESTOS",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO,
            font=FUENTE_TITULO
        ).pack(anchor="w")

        tk.Frame(
            contenido,
            bg=COLOR_LINEA,
            height=2
        ).pack(
            fill="x",
            pady=(8, 20)
        )

        # Solamente Administración tiene autorización
        # para registrar nuevos presupuestos.
        #
        # Cualquier otro rol podrá consultar los datos,
        # pero no tendrá acceso al formulario de registro.

        if self.rol == "administrador":
            self.crear_formulario(contenido)
        else:
            tk.Label(
                contenido,
                text="Modo consulta - Gerencia",
                bg=COLOR_FONDO,
                fg=COLOR_TEXTO_SECUNDARIO,
                font=FUENTE_NORMAL_NEGRITA
            ).pack(
                anchor="w",
                pady=(0, 15)
            )

        self.crear_tabla(contenido)

    # ==================================================
    # FORMULARIO DE PRESUPUESTOS MEDIANTE APU
    # ==================================================

    def crear_formulario(self, contenido):

        # Crea un panel blanco que contiene los campos
        # necesarios para registrar un presupuesto.
        # Mantiene el diseño corporativo de SEFEL.

        panel = tk.Frame(
            contenido,
            bg=COLOR_BLANCO,
            bd=1,
            relief="solid",
            padx=20,
            pady=15
        )

        panel.pack(
            fill="x",
            pady=(0, 20)
        )

        # Título del formulario de registro.

        tk.Label(
            panel,
            text="Registrar presupuesto mediante APU",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=("Arial", 14, "bold")
        ).grid(
            row=0,
            column=0,
            columnspan=3,
            sticky="w",
            pady=(0, 15)
        )

        # ==============================================
        # SELECTOR DE OBRA
        # ==============================================

        tk.Label(
            panel,
            text="Obra",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).grid(
            row=1,
            column=0,
            sticky="w",
            padx=5
        )

        # Combobox de solo lectura que permite seleccionar
        # una obra existente en la base de datos.
        # Evita ingresar nombres de obras manualmente.

        self.combo_obra = ttk.Combobox(
            panel,
            state="readonly",
            font=FUENTE_NORMAL,
            width=18
        )

        self.combo_obra.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=5,
            pady=(5, 10)
        )

        # ==============================================
        # SELECTOR DE PARTIDA
        # ==============================================

        tk.Label(
            panel,
            text="Partida",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).grid(
            row=1,
            column=1,
            sticky="w",
            padx=5
        )

        # Permite seleccionar una partida presupuestable.
        # Posteriormente cargaremos únicamente partidas
        # activas que tengan un APU válido.

        self.combo_partida = ttk.Combobox(
            panel,
            state="readonly",
            font=FUENTE_NORMAL,
            width=25
        )

        self.combo_partida.grid(
            row=2,
            column=1,
            sticky="ew",
            padx=5,
            pady=(5, 10)
        )

        # ==============================================
        # CANTIDAD DE OBRA
        # ==============================================

        tk.Label(
            panel,
            text="Cantidad",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).grid(
            row=1,
            column=2,
            sticky="w",
            padx=5
        )

        # Campo donde el administrador ingresa la cantidad
        # de unidades necesarias para ejecutar la partida.
        # Por ejemplo: 10 metros cúbicos de hormigonado.

        self.entrada_cantidad = tk.Entry(
            panel,
            font=FUENTE_ENTRADA,
            width=12
        )

        self.entrada_cantidad.grid(
            row=2,
            column=2,
            sticky="ew",
            padx=5,
            pady=(5, 10)
        )

        # ==============================================
        # INFORMACIÓN AUTOMÁTICA DE LA PARTIDA
        # ==============================================

        # Muestra la unidad de medida correspondiente
        # a la partida seleccionada.

        self.etiqueta_unidad = tk.Label(
            panel,
            text="Unidad: -",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        )

        self.etiqueta_unidad.grid(
            row=3,
            column=0,
            sticky="w",
            padx=5,
            pady=(5, 10)
        )

        # Muestra el costo unitario obtenido desde el APU.
        # Se utiliza Label en lugar de Entry para impedir
        # que el usuario modifique manualmente el precio.

        self.etiqueta_precio = tk.Label(
            panel,
            text="Costo unitario: $ 0,00",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        )

        self.etiqueta_precio.grid(
            row=3,
            column=1,
            sticky="w",
            padx=5,
            pady=(5, 10)
        )

        # Muestra el monto calculado mediante la fórmula:
        # cantidad de obra multiplicada por costo unitario.
        # El color rojo permite destacar el resultado.

        self.etiqueta_monto = tk.Label(
            panel,
            text="Total: $ 0,00",
            bg=COLOR_BLANCO,
            fg=COLOR_PRINCIPAL,
            font=("Arial", 12, "bold")
        )

        self.etiqueta_monto.grid(
            row=3,
            column=2,
            sticky="e",
            padx=5,
            pady=(5, 10)
        )

        # ==============================================
        # BOTÓN DE REGISTRO
        # ==============================================

        # Ejecuta la función de registro cuando el
        # administrador presiona el botón Guardar.
        #
        # La función guardar_presupuesto se encarga
        # de validar los datos antes de modificar SQLite.

        self.boton_guardar = tk.Button(
            panel,
            text="Guardar presupuesto",
            command=self.guardar_presupuesto,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA,
            relief="flat",
            cursor="hand2"
        )

        self.boton_guardar.grid(
            row=4,
            column=0,
            columnspan=3,
            sticky="ew",
            padx=5,
            pady=(10, 0)
        )

        # Distribuye el espacio disponible entre las
        # tres columnas del formulario.
        # La partida recibe más espacio porque su nombre
        # puede contener una descripción extensa.

        panel.columnconfigure(0, weight=1)
        panel.columnconfigure(1, weight=2)
        panel.columnconfigure(2, weight=1)

        # Carga las obras existentes utilizando la
        # función que ya tenía el módulo de presupuestos.

        self.cargar_obras()

        # Carga las partidas presupuestables una vez
        # que todos los componentes gráficos existen.

        self.cargar_partidas()
        # Ejecuta el cálculo automático cada vez que
        # el usuario selecciona una partida diferente.

        self.combo_partida.bind(
            "<<ComboboxSelected>>",
            self.calcular_monto
        )

        # Ejecuta el cálculo cada vez que cambia el
        # contenido del campo de cantidad, incluyendo
        # escritura, eliminación y pegado de texto.

        self.entrada_cantidad.bind(
            "<KeyRelease>",
            self.calcular_monto
        )

        # También actualiza el cálculo al abandonar
        # el campo de cantidad.

        self.entrada_cantidad.bind(
            "<FocusOut>",
            self.calcular_monto
        )
    # ==================================================
    # TABLA DETALLADA DE PRESUPUESTOS
    # ==================================================

    def crear_tabla(self, contenido):

        # Crea el panel que contiene la tabla de consulta.
        # Mantiene los colores y el diseño utilizados
        # en los demás módulos de la aplicación.

        panel_tabla = tk.Frame(
            contenido,
            bg=COLOR_BLANCO,
            bd=1,
            relief="solid",
            padx=15,
            pady=15
        )

        panel_tabla.pack(
            fill="both",
            expand=True
        )

        # Título de la sección de presupuestos registrados.

        tk.Label(
            panel_tabla,
            text="Presupuestos registrados",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).pack(
            anchor="w",
            pady=(0, 10)
        )

        # ==============================================
        # FILTRO DE PRESUPUESTOS POR OBRA
        # ==============================================

        # Crea un contenedor para organizar el selector
        # que permite filtrar los presupuestos registrados.

        panel_filtro = tk.Frame(
            panel_tabla,
            bg=COLOR_BLANCO
        )

        panel_filtro.pack(
            fill="x",
            pady=(0, 10)
        )

        tk.Label(
            panel_filtro,
            text="Filtrar por obra:",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).pack(
            side="left",
            padx=(0, 10)
        )

        # Selector de solo lectura que permite consultar
        # todas las obras o una obra específica.
        #
        # Es independiente del selector utilizado para
        # registrar nuevos presupuestos.

        self.combo_filtro_obra = ttk.Combobox(
            panel_filtro,
            state="readonly",
            font=FUENTE_NORMAL,
            width=30
        )

        self.combo_filtro_obra.pack(
            side="left"
        )

        # Recupera las obras directamente desde SQLite.
        # Utilizamos una lista independiente porque
        # Gerencia no tiene acceso al formulario de registro.

        self.obras_filtro = obtener_obras()

        # La primera opción permite visualizar todos
        # los presupuestos sin aplicar ningún filtro.

        opciones = ["Todas las obras"]

        opciones.extend(
            f"{obra[0]} - {obra[1]}"
            for obra in self.obras_filtro
        )

        self.combo_filtro_obra["values"] = opciones

        # Selecciona inicialmente todas las obras.

        self.combo_filtro_obra.current(0)

        # Actualiza la tabla automáticamente cada vez
        # que el usuario selecciona una opción diferente.

        self.combo_filtro_obra.bind(
            "<<ComboboxSelected>>",
            self.filtrar_presupuestos
        )

        # Contenedor independiente para organizar la tabla
        # y sus barras de desplazamiento.

        contenedor_tabla = tk.Frame(
            panel_tabla,
            bg=COLOR_BLANCO
        )

        contenedor_tabla.pack(
            fill="both",
            expand=True
        )

        # Define las siete columnas que mostrarán
        # la información detallada de cada presupuesto.

        columnas = (
            "obra",
            "codigo",
            "partida",
            "unidad",
            "cantidad",
            "precio_unitario",
            "monto"
        )

        # Treeview permite representar los registros
        # recuperados desde SQLite mediante filas
        # y columnas organizadas.

        self.tabla = ttk.Treeview(
            contenedor_tabla,
            columns=columnas,
            show="headings",
            selectmode="browse"
        )

        # Define el título, ancho y alineación
        # de cada columna de la tabla.
        #
        # Los valores monetarios se alinean a la derecha
        # para facilitar su lectura y comparación.

        configuracion = [
            ("obra", "Obra", 150, "w"),
            ("codigo", "Código", 100, "center"),
            ("partida", "Partida", 180, "w"),
            ("unidad", "Unidad", 70, "center"),
            ("cantidad", "Cantidad", 85, "e"),
            ("precio_unitario", "Precio unitario", 130, "e"),
            ("monto", "Monto", 140, "e")
        ]

        # Recorre la configuración para aplicar las
        # propiedades correspondientes a cada columna.
        # Evita repetir instrucciones innecesariamente.

        for columna, titulo, ancho, alineacion in configuracion:

            self.tabla.heading(
                columna,
                text=titulo
            )

            self.tabla.column(
                columna,
                width=ancho,
                minwidth=60,
                anchor=alineacion,
                stretch=False
            )

        # Barra vertical para consultar registros cuando
        # la cantidad de filas supera el espacio visible.

        barra_vertical = ttk.Scrollbar(
            contenedor_tabla,
            orient="vertical",
            command=self.tabla.yview
        )

        # Barra horizontal para consultar todas las
        # columnas cuando la ventana es demasiado pequeña.

        barra_horizontal = ttk.Scrollbar(
            contenedor_tabla,
            orient="horizontal",
            command=self.tabla.xview
        )

        # Conecta ambas barras de desplazamiento
        # con los movimientos de la tabla.

        self.tabla.configure(
            yscrollcommand=barra_vertical.set,
            xscrollcommand=barra_horizontal.set
        )

        # Organiza los componentes mediante grid
        # para mantener las barras junto a la tabla.

        self.tabla.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        barra_vertical.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        barra_horizontal.grid(
            row=1,
            column=0,
            sticky="ew"
        )

        # Permite que la tabla se adapte al tamaño
        # disponible dentro de la ventana principal.

        contenedor_tabla.rowconfigure(0, weight=1)
        contenedor_tabla.columnconfigure(0, weight=1)

        # Define un color diferente para identificar
        # los presupuestos antiguos que no poseen APU.

        self.tabla.tag_configure(
            "antiguo",
            foreground=COLOR_TEXTO_SECUNDARIO
        )

        # Explica el significado de los campos vacíos
        # presentes en los presupuestos anteriores.

        tk.Label(
            panel_tabla,
            text="Los guiones indican datos no disponibles en registros antiguos.",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=("Arial", 9)
        ).pack(
            anchor="w",
            pady=(10, 0)
        )

        # ==============================================
        # RESUMEN DEL MONTO PRESUPUESTADO
        # ==============================================

        # Crea un panel inferior para mostrar el total
        # correspondiente a los presupuestos consultados.

        panel_total = tk.Frame(
            panel_tabla,
            bg=COLOR_FONDO,
            padx=12,
            pady=10
        )

        panel_total.pack(
            fill="x",
            pady=(10, 0)
        )

        # Indica la cantidad de registros que coinciden
        # con el filtro seleccionado por el usuario.

        self.etiqueta_registros = tk.Label(
            panel_total,
            text="Registros: 0",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        )

        self.etiqueta_registros.pack(
            side="left"
        )

        # Muestra la suma de los montos presupuestados.
        # El color corporativo permite destacar el total.

        self.etiqueta_total = tk.Label(
            panel_total,
            text="Total presupuestado: $ 0,00",
            bg=COLOR_FONDO,
            fg=COLOR_PRINCIPAL,
            font=("Arial", 13, "bold")
        )

        self.etiqueta_total.pack(
            side="right"
        )

        # Carga los registros almacenados en SQLite.

        self.cargar_presupuestos()

    # ==================================================
    # CARGA DE OBRAS DISPONIBLES
    # ==================================================

    def cargar_obras(self):

        # Recupera las obras registradas en SQLite.
        # Conservamos los registros completos para obtener
        # posteriormente el identificador de la obra.

        self.obras = obtener_obras()

        # Genera los textos que aparecerán en el selector.
        # Incluimos el identificador para distinguir obras
        # que eventualmente tengan el mismo nombre.

        nombres = [
            f"{obra[0]} - {obra[1]}"
            for obra in self.obras
        ]

        # Asigna las obras disponibles al Combobox.

        self.combo_obra["values"] = nombres

        # Deja el selector vacío para que el administrador
        # seleccione conscientemente la obra correspondiente.
        # Esto evita registrar presupuestos en una obra
        # seleccionada automáticamente por el sistema.

        self.combo_obra.set("")

    # ==================================================
    # CARGA DE PARTIDAS PRESUPUESTABLES
    # ==================================================

    def cargar_partidas(self):

        # Recupera las partidas activas que contienen
        # un análisis de precios unitarios válido.
        #
        # La función de base de datos excluye partidas
        # sin APU y aquellas con recursos inactivos.

        self.partidas = obtener_partidas_presupuestables()

        # Construye los textos visibles en el selector
        # utilizando el código y nombre de cada partida.
        #
        # Ejemplo: PAR-002 - Hormigonado.

        nombres = [
            f"{partida[1]} - {partida[2]}"
            for partida in self.partidas
        ]

        # Incorpora las partidas disponibles al Combobox.

        self.combo_partida["values"] = nombres

        # Evita seleccionar automáticamente una partida
        # para reducir posibles errores de registro.

        self.combo_partida.set("")

        # Si no existen partidas presupuestables,
        # informa al usuario mediante la etiqueta de precio.
        # Esto permite distinguir un catálogo vacío
        # de un selector que todavía no se ha utilizado.

        if not self.partidas:

            self.etiqueta_precio.config(
                text="No hay partidas con APU válido"
            )

        else:

            self.etiqueta_precio.config(
                text="Costo unitario: $ 0,00"
            )

    # ==================================================
    # FORMATO MONETARIO
    # ==================================================

    def formatear_moneda(self, monto):

        # Convierte un valor numérico al formato monetario
        # utilizado en Chile.
        #
        # Ejemplo:
        # 70000.0 se transforma en $ 70.000,00.
        #
        # Este formato solamente modifica la presentación
        # visual, no el valor almacenado en SQLite.

        return (
            f"$ {monto:,.2f}"
            .replace(",", "X")
            .replace(".", ",")
            .replace("X", ".")
        )

    # ==================================================
    # CÁLCULO AUTOMÁTICO DEL PRESUPUESTO
    # ==================================================

    def calcular_monto(self, event=None):

        # Obtiene la posición de la partida seleccionada
        # dentro del selector.
        #
        # El parámetro event permite ejecutar esta función
        # automáticamente cuando el usuario interactúa
        # con los componentes gráficos.

        indice = self.combo_partida.current()

        # Si no existe una partida seleccionada,
        # restablece las etiquetas y detiene el cálculo.

        if indice == -1:

            self.etiqueta_unidad.config(
                text="Unidad: -"
            )

            self.etiqueta_precio.config(
                text=(
                    "Costo unitario: $ 0,00"
                    if self.partidas
                    else "No hay partidas con APU válido"
                )
            )

            self.etiqueta_monto.config(
                text="Total: $ 0,00"
            )

            return

        # Recupera el registro completo de la partida.
        # El índice 3 contiene su unidad de medida
        # y el índice 4 contiene el costo unitario.

        partida = self.partidas[indice]

        unidad = partida[3]
        precio_unitario = partida[4]

        # Actualiza la información de la partida
        # seleccionada dentro del formulario.

        self.etiqueta_unidad.config(
            text=f"Unidad: {unidad}"
        )

        self.etiqueta_precio.config(
            text=(
                "Costo unitario: "
                f"{self.formatear_moneda(precio_unitario)}"
            )
        )

        # Recupera la cantidad ingresada por el usuario.
        # replace permite utilizar coma o punto decimal.

        cantidad_texto = (
            self.entrada_cantidad.get()
            .strip()
            .replace(",", ".")
        )

        # Si el campo está vacío, muestra un total de cero
        # mientras el usuario comienza a escribir.

        if not cantidad_texto:

            self.etiqueta_monto.config(
                text="Total: $ 0,00"
            )

            return

        # Convierte el texto ingresado en un número decimal.
        # Si contiene letras u otros caracteres inválidos,
        # informa del problema sin cerrar la aplicación.

        try:

            cantidad = float(cantidad_texto)

        except (ValueError, OverflowError):

            self.etiqueta_monto.config(
                text="Cantidad inválida"
            )

            return

        # Comprueba que la cantidad sea mayor que cero
        # y que no corresponda a un valor infinito
        # o numéricamente indefinido.

        if not math.isfinite(cantidad) or cantidad <= 0:

            self.etiqueta_monto.config(
                text="Cantidad inválida"
            )

            return

        # Calcula el costo total multiplicando la cantidad
        # necesaria por el costo unitario de la partida.

        monto = cantidad * precio_unitario

        # Evita mostrar resultados infinitos cuando
        # se ingresan cantidades excesivamente grandes.

        if not math.isfinite(monto):

            self.etiqueta_monto.config(
                text="Monto fuera de rango"
            )

            return

        # Actualiza visualmente el monto presupuestado
        # utilizando el formato monetario chileno.

        self.etiqueta_monto.config(
            text=f"Total: {self.formatear_moneda(monto)}"
        )

    # ==================================================
    # REGISTRO DE PRESUPUESTOS MEDIANTE APU
    # ==================================================

    def guardar_presupuesto(self):

        # Verifica que el usuario tenga permisos de
        # administrador antes de realizar un registro.
        #
        # Esta comprobación complementa la restricción
        # visual aplicada al formulario de Gerencia.

        if self.rol != "administrador":

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Acceso denegado",
                "No tiene permisos para registrar presupuestos."
            )

            return

        # Recupera las posiciones seleccionadas en los
        # Combobox de obras y partidas.

        indice_obra = self.combo_obra.current()
        indice_partida = self.combo_partida.current()

        # Verifica que exista una obra seleccionada.

        if indice_obra == -1:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Obra requerida",
                "Debe seleccionar una obra."
            )

            return

        # Verifica que exista una partida seleccionada.

        if indice_partida == -1:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Partida requerida",
                "Debe seleccionar una partida con APU válido."
            )

            return

        # Recupera la cantidad ingresada y permite
        # utilizar coma o punto como separador decimal.

        cantidad_texto = (
            self.entrada_cantidad.get()
            .strip()
            .replace(",", ".")
        )

        # Comprueba que el campo no esté vacío.

        if not cantidad_texto:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Cantidad requerida",
                "Debe ingresar una cantidad."
            )

            return

        # Convierte la cantidad ingresada en un número
        # decimal para realizar las operaciones matemáticas.

        try:

            cantidad = float(cantidad_texto)

        except (ValueError, OverflowError):

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Cantidad inválida",
                "La cantidad debe ser un valor numérico."
            )

            return

        # Rechaza cantidades negativas, iguales a cero,
        # infinitas o numéricamente indefinidas.

        if not math.isfinite(cantidad) or cantidad <= 0:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Cantidad inválida",
                "La cantidad debe ser un número finito mayor que cero."
            )

            return

        # Recupera los identificadores reales de la obra
        # y la partida desde las listas cargadas.
        #
        # Los identificadores permiten relacionar
        # correctamente los registros dentro de SQLite.

        obra_id = self.obras[indice_obra][0]

        partida = self.partidas[indice_partida]

        partida_id = partida[0]
        precio_unitario = partida[4]

        # Calcula el monto para comprobar que el resultado
        # sea válido antes de enviarlo a la base de datos.

        monto = cantidad * precio_unitario

        # Comprobamos la condición requerida antes de continuar.
        if not math.isfinite(monto):

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Monto inválido",
                "El monto calculado supera el rango permitido."
            )

            return

        # Solicita confirmación antes de guardar.
        # Permite revisar los datos y evitar registros
        # accidentales en una obra incorrecta.

        confirmar = messagebox.askyesno(
            "Confirmar presupuesto",
            f"Obra: {self.obras[indice_obra][1]}\n"
            f"Partida: {partida[2]}\n"
            f"Cantidad: {cantidad:g} {partida[3]}\n"
            f"Costo unitario: {self.formatear_moneda(precio_unitario)}\n"
            f"Total estimado: {self.formatear_moneda(monto)}\n\n"
            "¿Desea registrar este presupuesto?"
        )

        # Comprobamos la condición requerida antes de continuar.
        if not confirmar:
            return

        # Envía los identificadores y la cantidad a SQLite.
        #
        # La función agregar_presupuesto_apu consulta
        # nuevamente el costo vigente del APU y guarda
        # una copia histórica del precio unitario.
        #
        # Esto permite conservar el presupuesto aunque
        # posteriormente cambien los precios de recursos.

        try:

            resultado = agregar_presupuesto_apu(
                obra_id,
                partida_id,
                cantidad
            )

        except sqlite3.Error as error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Error de base de datos",
                f"No se pudo registrar el presupuesto.\n\n{error}"
            )

            return

        # Si la base de datos rechaza el registro,
        # informa al usuario y conserva el formulario.

        if not resultado:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Registro rechazado",
                "No se pudo registrar el presupuesto.\n"
                "Verifique que la obra y el APU sean válidos."
            )

            return

        # Informa que el registro fue almacenado
        # correctamente en la base de datos.

        messagebox.showinfo(
            "Presupuesto registrado",
            "El presupuesto se registró correctamente."
        )

        # Actualiza la tabla para mostrar el nuevo registro
        # sin necesidad de reiniciar la aplicación.

        self.cargar_presupuestos()

        # Limpia los campos del formulario después
        # de completar correctamente el registro.

        self.combo_obra.set("")
        self.entrada_cantidad.delete(0, tk.END)

        # Recarga las partidas para obtener sus costos
        # vigentes y restablece las etiquetas del cálculo.

        self.cargar_partidas()
        self.calcular_monto()

    # ==================================================
    # FILTRADO DE PRESUPUESTOS
    # ==================================================

    def filtrar_presupuestos(self, event=None):

        # Actualiza la tabla cuando cambia la obra
        # seleccionada en el filtro.
        #
        # La función cargar_presupuestos se encargará
        # de consultar únicamente los registros necesarios.

        self.cargar_presupuestos()

    # ==================================================
    # CARGA DE PRESUPUESTOS DETALLADOS
    # ==================================================

    def cargar_presupuestos(self):

        # Recupera la posición seleccionada en el filtro.
        # La posición cero corresponde a Todas las obras.

        indice = self.combo_filtro_obra.current()

        obra_id = None

        # Si se selecciona una obra específica, recupera
        # su identificador desde la lista de obras.
        #
        # Restamos uno porque la primera opción del
        # Combobox corresponde a Todas las obras.

        if indice > 0:

            obra_id = self.obras_filtro[indice - 1][0]

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Cuando obra_id es None, recupera todos
            # los presupuestos registrados.
            #
            # Cuando contiene un identificador, recupera
            # solamente los presupuestos de esa obra.

            presupuestos = obtener_presupuestos_detallados(
                obra_id
            )

        except sqlite3.Error as error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Error de base de datos",
                f"No se pudieron consultar los presupuestos.\n\n{error}"
            )

            return

        # Elimina las filas visibles antes de actualizar
        # la tabla para evitar registros duplicados.
        #
        # Esta operación solamente modifica la interfaz.
        # No elimina información de SQLite.

        for registro in self.tabla.get_children():

            self.tabla.delete(registro)

        # Recorre los presupuestos recuperados
        # y obtiene los campos de cada registro.

        for presupuesto in presupuestos:

            presupuesto_id = presupuesto[0]
            nombre_obra = presupuesto[2]
            partida_id = presupuesto[3]
            codigo = presupuesto[4]
            nombre_partida = presupuesto[5]
            unidad = presupuesto[6]
            cantidad = presupuesto[7]
            precio_unitario = presupuesto[8]
            monto = presupuesto[9]

            # Los presupuestos antiguos contienen None
            # en los campos que fueron incorporados
            # durante la ampliación de la base de datos.
            #
            # Mostramos un guion en lugar de inventar
            # cantidades, unidades o precios históricos.

            codigo_visible = (
                f"PRE-{presupuesto_id:06d} / {codigo or '-'}"
            )

            unidad_visible = (
                unidad if unidad is not None else "-"
            )

            cantidad_visible = (
                f"{cantidad:g}".replace(".", ",")
                if cantidad is not None
                else "-"
            )

            precio_visible = (
                self.formatear_moneda(precio_unitario)
                if precio_unitario is not None
                else "-"
            )

            # Identifica los registros anteriores a la
            # implementación del análisis de precios.

            etiquetas = (
                ("antiguo",)
                if partida_id is None
                else ()
            )

            # Inserta una fila utilizando el identificador
            # real del presupuesto.
            #
            # Los precios mostrados corresponden a los
            # valores históricos guardados en SQLite,
            # no a los precios actuales del APU.

            self.tabla.insert(
                "",
                "end",
                iid=str(presupuesto_id),
                values=(
                    nombre_obra,
                    codigo_visible,
                    nombre_partida,
                    unidad_visible,
                    cantidad_visible,
                    precio_visible,
                    self.formatear_moneda(monto)
                ),
                tags=etiquetas
            )

        # ==============================================
        # CÁLCULO DEL TOTAL PRESUPUESTADO
        # ==============================================

        # Suma los montos históricos de los presupuestos
        # recuperados mediante la consulta.
        #
        # El índice 9 corresponde al monto almacenado
        # de cada presupuesto.
        #
        # Utilizamos los mismos registros que aparecen
        # en la tabla para mantener la coherencia entre
        # la información visible y el total mostrado.

        total = sum(
            presupuesto[9]
            for presupuesto in presupuestos
        )

        # Actualiza la cantidad de registros visibles.

        self.etiqueta_registros.config(
            text=f"Registros: {len(presupuestos)}"
        )

        # Actualiza el monto total utilizando
        # el formato monetario chileno.

        self.etiqueta_total.config(
            text=(
                "Total presupuestado: "
                f"{self.formatear_moneda(total)}"
            )
        )

    # Abre el módulo de recursos conservando la ventana y el contexto de usuario.
    def ir_recursos(self):
        """
        Permite acceder al maestro de recursos desde
        la pantalla de Presupuestos.
        """

        # Importamos la clase encargada de construir
        # la interfaz gráfica del maestro de recursos.
        # La importación se realiza dentro de la función
        # para evitar dependencias circulares.

        from .resources_view import ResourcesView

        # Reutilizamos la ventana principal y enviamos
        # el usuario y su rol actual para conservar
        # los permisos establecidos al iniciar sesión.

        ResourcesView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de partidas.
    # Abre el módulo de partidas conservando la ventana y el contexto de usuario.
    def ir_partidas(self):

        # Importamos la pantalla del maestro de partidas
        # dentro de la función para evitar importaciones
        # circulares entre los diferentes módulos.

        from .partidas_view import PartidasView

        # Abrimos la pantalla utilizando la misma ventana
        # y conservando los datos de la sesión actual.
        # Esto permite mantener los permisos del usuario
        # durante la navegación entre módulos.

        PartidasView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de obras.
    # Abre el módulo de obras conservando la ventana y el contexto de usuario.
    def ir_obras(self):
        from .main_view import MainView

        MainView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abre el centro de reportes conservando
    # el usuario autenticado y su rol.

    def ir_reportes(self):

        from .reportes_view import ReportesView

        ReportesView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abre el módulo de cotizaciones conservando
    # el usuario autenticado y su rol correspondiente.
    def ir_cotizaciones(self):

        from .cotizaciones_view import CotizacionesView

        CotizacionesView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de gastos.
    # Abre el módulo de gastos conservando la ventana y el contexto de usuario.
    def ir_gastos(self):
        from .expenses_view import ExpensesView

        ExpensesView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de comparacion.
    # Abre el módulo de comparacion conservando la ventana y el contexto de usuario.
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

        # Elimina los elementos gráficos de la pantalla
        # actual sin cerrar la aplicación ni borrar
        # los presupuestos almacenados en SQLite.

        self.limpiar()

        # Regresa a la pantalla de inicio de sesión,
        # permitiendo ingresar nuevamente con otro usuario.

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

    # Permite acceder al nuevo módulo de cotizaciones
    # conservando el usuario y su rol actual.
    def ir_cotizaciones(self):

        from .cotizaciones_view import CotizacionesView

        CotizacionesView(
            self.ventana,
            self.usuario,
            self.rol
        )