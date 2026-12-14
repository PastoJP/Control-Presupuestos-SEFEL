import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import math

# ======================================================
# ESTILOS CORPORATIVOS
# ======================================================

# Importamos los colores y fuentes desde styles.py.
# Esto permite mantener el diseño corporativo de SEFEL
# sin tener que definir nuevamente los estilos.

from .styles import (
    COLOR_PRINCIPAL,
    COLOR_PRINCIPAL_ACTIVO,
    COLOR_FONDO,
    COLOR_BLANCO,
    COLOR_TEXTO,
    COLOR_TEXTO_SECUNDARIO,
    COLOR_LINEA,
    COLOR_SELECCION,
    FUENTE_TITULO,
    FUENTE_NORMAL,
    FUENTE_NORMAL_NEGRITA,
    FUENTE_ENTRADA
)


# ======================================================
# FUNCIONES DE BASE DE DATOS
# ======================================================

# Importamos las siete funciones desarrolladas y probadas
# anteriormente para administrar los análisis de precios
# unitarios.
#
# Esto permite separar la interfaz gráfica de las
# operaciones realizadas sobre SQLite.

from .cliente_api import (
    obtener_partidas_activas,
    obtener_recursos_activos,
    agregar_recurso_apu,
    obtener_detalle_apu,
    actualizar_cantidad_apu,
    eliminar_recurso_apu,
    obtener_total_apu
)


# Vista o componente APUView del sistema.
# Agrupa el estado y las operaciones de APUView dentro del módulo apu_view.
class APUView:

    # ==================================================
    # INICIALIZACIÓN DE LA PANTALLA
    # ==================================================

    def __init__(self, ventana, usuario, rol):

        # Conservamos la ventana principal y los datos
        # de la sesión actual.
        #
        # El rol permite diferenciar los permisos de
        # Administración y Gerencia durante la navegación.

        self.ventana = ventana
        self.usuario = usuario
        self.rol = rol

        # Almacena temporalmente las partidas disponibles
        # para seleccionarlas desde la interfaz gráfica.

        self.partidas = {}

        # Almacena los recursos asociados al APU utilizando
        # el identificador de cada asociación.

        self.detalles = {}

        # None indica que todavía no existe una partida
        # seleccionada por el usuario.

        self.partida_id = None

        # Elimina la pantalla anterior y construye
        # la interfaz correspondiente al módulo APU.

        self.limpiar()
        self.crear_interfaz()
        from .sincronizacion import iniciar
        iniciar(self, lambda: self.cargar_partidas())

    def limpiar(self):

        # Destruye los elementos gráficos de la pantalla
        # anterior sin cerrar la aplicación.
        #
        # Esta operación no modifica ni elimina
        # información almacenada en SQLite.

        for widget in self.ventana.winfo_children():
            widget.destroy()

    # Creamos interfaz.
    def crear_interfaz(self):

        # Organiza la pantalla en tres secciones:
        #
        # 1. Barra superior corporativa.
        # 2. Menú lateral de navegación.
        # 3. Contenido principal del módulo APU.

        self.crear_barra_superior()

        # Creamos el contenedor (cuerpo).
        cuerpo = tk.Frame(
            self.ventana,
            bg=COLOR_FONDO
        )

        cuerpo.pack(fill="both", expand=True)

        self.crear_menu(cuerpo)
        self.crear_contenido(cuerpo)

    # ==================================================
    # BARRA SUPERIOR
    # ==================================================

    def crear_barra_superior(self):

        # Crea el encabezado corporativo de SEFEL.
        # Mantiene las mismas dimensiones y colores
        # utilizados en los demás módulos.

        barra = tk.Frame(
            self.ventana,
            bg=COLOR_PRINCIPAL,
            height=55
        )

        barra.pack(fill="x")
        barra.pack_propagate(False)

        # Muestra el nombre de la aplicación
        # en el extremo izquierdo del encabezado.

        tk.Label(
            barra,
            text="SEFEL | Control de presupuestos y gastos",
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=("Arial", 13, "bold")
        ).pack(side="left", padx=25)

        # Identifica el tipo de aplicación
        # en el extremo derecho del encabezado.

        tk.Label(
            barra,
            text="Aplicación de escritorio",
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=("Arial", 9)
        ).pack(side="right", padx=25)

    # ==================================================
    # MENÚ LATERAL
    # ==================================================

    def crear_menu(self, cuerpo):

        # Crea el menú lateral que permite navegar
        # entre los diferentes módulos de SEFEL.
        #
        # Utilizamos un ancho fijo de 170 píxeles
        # para mantener el diseño de las demás pantallas.

        menu = tk.Frame(
            cuerpo,
            bg=COLOR_BLANCO,
            width=170
        )

        menu.pack(side="left", fill="y")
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

        # Cada opción contiene el nombre del módulo
        # y el método encargado de abrir su pantalla.
        #
        # APU utiliza None porque corresponde al módulo
        # que se encuentra abierto actualmente.

        opciones = [
            ("Obras", self.ir_obras),
            ("Recursos", self.ir_recursos),
            ("Partidas", self.ir_partidas),
            ("APU", None),
            ("Presupuestos", self.ir_presupuestos),
            ("Gastos", self.ir_gastos),
            ("Comparar costos", self.ir_comparacion),
            ("Reportes", self.ir_reportes)
        ]

        for texto, comando in opciones:

            # Comprueba si la opción corresponde al APU.
            # Esto permite destacar visualmente el módulo
            # seleccionado mediante el color corporativo.

            seleccionado = texto == "APU"

            tk.Button(
                menu,
                text=texto,
                command=comando,
                bg=COLOR_SELECCION if seleccionado else COLOR_BLANCO,
                fg=COLOR_TEXTO,
                activebackground=COLOR_SELECCION,
                relief="flat",
                anchor="w",
                padx=20,
                pady=8,
                font=FUENTE_NORMAL_NEGRITA if seleccionado else FUENTE_NORMAL
            ).pack(fill="x")

        # El espacio expandible mantiene los datos
        # del usuario en la parte inferior del menú,
        # independientemente del tamaño de la ventana.

        tk.Frame(
            menu,
            bg=COLOR_BLANCO
        ).pack(fill="both", expand=True)

        # Línea divisoria que separa las opciones
        # de navegación de los datos de la sesión.

        tk.Frame(
            menu,
            bg=COLOR_LINEA,
            height=1
        ).pack(fill="x", padx=15)

        # Muestra el nombre del usuario que mantiene
        # actualmente una sesión iniciada.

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

        # Permite cerrar la sesión desde el módulo APU
        # sin tener que regresar a la pantalla de Obras.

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

    # ==================================================
    # NAVEGACIÓN ENTRE MÓDULOS
    # ==================================================

    # Las importaciones se realizan dentro de cada método
    # para evitar importaciones circulares entre pantallas.
    #
    # En cada cambio de módulo conservamos la ventana,
    # el usuario y su rol original.
    #
    # Esto evita que un usuario de Gerencia obtenga
    # permisos de Administración durante la navegación.

    def ir_obras(self):

        # Abre la pantalla principal de Obras.

        from .main_view import MainView

        MainView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de recursos.
    # Abre el módulo de recursos conservando la ventana y el contexto de usuario.
    def ir_recursos(self):

        # Abre el maestro de recursos, donde se pueden
        # consultar los materiales, equipos, herramientas
        # y mano de obra registrados.

        from .resources_view import ResourcesView

        ResourcesView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de partidas.
    # Abre el módulo de partidas conservando la ventana y el contexto de usuario.
    def ir_partidas(self):

        # Abre el maestro de partidas constructivas
        # utilizadas para elaborar los APU.

        from .partidas_view import PartidasView

        PartidasView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de presupuestos.
    # Abre el módulo de presupuestos conservando la ventana y el contexto de usuario.
    def ir_presupuestos(self):

        # Abre el módulo de presupuestos manteniendo
        # los permisos correspondientes al usuario.

        from .budget_view import BudgetView

        BudgetView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de gastos.
    # Abre el módulo de gastos conservando la ventana y el contexto de usuario.
    def ir_gastos(self):

        # Abre el módulo de registro y consulta
        # de gastos asociados a las obras.

        from .expenses_view import ExpensesView

        ExpensesView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de comparacion.
    # Abre el módulo de comparacion conservando la ventana y el contexto de usuario.
    def ir_comparacion(self):

        # Abre el módulo encargado de comparar
        # los costos presupuestados con los gastos reales.
        #
        # El rol se entrega mediante un argumento
        # nombrado para respetar la estructura de CompareView.

        from .compare_view import CompareView

        CompareView(
            self.ventana,
            self.usuario,
            rol=self.rol
        )

    # Cerramos sesion.
    # Encapsula la operación de cerrar sesion dentro de apu_view para separar esta responsabilidad del resto del flujo.
    def cerrar_sesion(self):

        # Elimina los elementos gráficos del módulo APU
        # y devuelve al usuario a la pantalla de acceso.
        #
        # Los datos guardados en SQLite se conservan.
        # Para volver a ingresar será necesario autenticarse.

        from .login import LoginView

        self.limpiar()

        from .cliente_api import logout, ErrorAPI
        # Controlamos las excepciones que puedan producirse durante la operación.
        try:
            logout()
        except ErrorAPI:
            pass
        LoginView(self.ventana)

    # ==================================================
    # CONTENIDO PRINCIPAL
    # ==================================================

    def crear_contenido(self, cuerpo):

        # Crea el contenedor principal del módulo APU.
        # Utilizamos los mismos márgenes y colores
        # que en los maestros de recursos y partidas.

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

        # Título principal del módulo.

        tk.Label(
            contenido,
            text="ANÁLISIS DE PRECIOS UNITARIOS",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO,
            font=FUENTE_TITULO
        ).pack(anchor="w")

        # Línea divisoria que separa el título
        # del resto del contenido.

        tk.Frame(
            contenido,
            bg=COLOR_LINEA,
            height=2
        ).pack(fill="x", pady=(8, 8))

        tk.Label(
            contenido,
            text="Administración de recursos y costos por partida",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        ).pack(anchor="w", pady=(0, 15))

        # Informa que Gerencia solamente puede consultar
        # los análisis de precios unitarios.

        if self.rol != "administrador":

            tk.Label(
                contenido,
                text="Modo consulta - Gerencia",
                bg=COLOR_FONDO,
                fg=COLOR_TEXTO_SECUNDARIO,
                font=FUENTE_NORMAL_NEGRITA
            ).pack(anchor="w", pady=(0, 10))

        # Panel blanco que contiene los elementos
        # necesarios para consultar y administrar el APU.

        panel = tk.Frame(
            contenido,
            bg=COLOR_BLANCO,
            bd=1,
            relief="solid",
            padx=15,
            pady=15
        )

        panel.pack(fill="both", expand=True)

        # Construye el selector de partidas disponibles.

        self.crear_selector_partidas(panel)

        # Los botones de modificación solamente estarán
        # disponibles para el perfil de Administración.

        if self.rol == "administrador":
            self.crear_botones(panel)

        # Construye la tabla de recursos asociados
        # y la sección que muestra el costo unitario.

        self.crear_tabla(panel)
        self.crear_resumen(panel)

        # Consulta las partidas después de construir
        # todos los elementos gráficos necesarios.

        self.cargar_partidas()

    # ==================================================
    # SELECTOR DE PARTIDAS
    # ==================================================

    def crear_selector_partidas(self, panel):

        # Indica al usuario que debe seleccionar
        # una partida antes de administrar sus recursos.

        tk.Label(
            panel,
            text="Seleccionar partida",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).pack(anchor="w")

        # Combobox crea una lista desplegable.
        #
        # El estado readonly impide escribir partidas
        # inexistentes o modificar manualmente sus nombres.
        #
        # Solo permite seleccionar registros disponibles
        # en el maestro de partidas.

        self.selector_partidas = ttk.Combobox(
            panel,
            state="readonly",
            font=FUENTE_ENTRADA
        )

        self.selector_partidas.pack(
            fill="x",
            pady=(5, 10),
            ipady=4
        )

        # Este evento ejecuta seleccionar_partida()
        # cada vez que el usuario cambia de partida.
        #
        # Así podremos actualizar automáticamente
        # los recursos y costos correspondientes.

        self.selector_partidas.bind(
            "<<ComboboxSelected>>",
            self.seleccionar_partida
        )

        # Etiqueta que muestra la unidad de medida
        # de la partida seleccionada.
        #
        # Permite identificar si el costo calculado
        # corresponde a un m2, m3, unidad, etc.

        self.etiqueta_unidad = tk.Label(
            panel,
            text="Unidad de partida: -",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        )

        self.etiqueta_unidad.pack(
            anchor="w",
            pady=(0, 15)
        )

    # Cargamos partidas.
    # Carga partidas y actualiza los datos utilizados por esta pantalla.
    def cargar_partidas(self):

        # Consulta las partidas activas registradas
        # en la base de datos SQLite.

        try:

            # Obtenemos partidas activas.
            datos = obtener_partidas_activas()

        except sqlite3.Error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Error de base de datos",
                "No fue posible consultar las partidas."
            )

            return

        # Limpia la información almacenada temporalmente
        # para evitar conservar registros desactualizados.

        seleccion_anterior = self.selector_partidas.get()
        self.partidas.clear()

        opciones = []

        for partida in datos:

            # Recupera los cuatro campos entregados
            # por obtener_partidas_activas().

            partida_id, codigo, nombre, unidad = partida

            # Combina el código y el nombre para facilitar
            # la identificación visual de cada partida.

            texto = f"{codigo} - {nombre}"

            opciones.append(texto)

            # Relaciona el texto visible del selector
            # con los datos originales de SQLite.
            #
            # Esto permite recuperar posteriormente
            # el identificador real de la partida.

            self.partidas[texto] = partida

        # Incorpora las partidas disponibles
        # dentro de la lista desplegable.

        self.selector_partidas["values"] = opciones

        # Si existen partidas activas, selecciona
        # automáticamente la primera de la lista.

        if opciones:

            self.selector_partidas.current(opciones.index(seleccion_anterior) if seleccion_anterior in opciones else 0)
            self.seleccionar_partida()

        else:

            # Si no existen partidas disponibles,
            # informa al usuario y limpia la selección.

            self.selector_partidas.set("")
            self.partida_id = None

            self.etiqueta_unidad.config(
                text="No existen partidas activas."
            )

            self.cargar_detalle()

    # Seleccionamos partida.
    # Encapsula la operación de seleccionar partida dentro de apu_view para separar esta responsabilidad del resto del flujo.
    def seleccionar_partida(self, event=None):

        # Recupera el texto seleccionado por el usuario
        # dentro de la lista desplegable.

        texto = self.selector_partidas.get()

        # Busca los datos originales de la partida
        # dentro del diccionario creado anteriormente.

        partida = self.partidas.get(texto)

        # Comprueba que exista una selección válida
        # antes de consultar sus recursos asociados.

        if partida is None:

            self.partida_id = None

            self.etiqueta_unidad.config(
                text="Unidad de partida: -"
            )

            self.cargar_detalle()

            return

        # Recupera el identificador real de SQLite.
        # Este ID permite consultar únicamente los
        # recursos asociados a la partida seleccionada.

        self.partida_id = partida[0]

        # La posición 3 corresponde a la unidad de medida.

        unidad = partida[3]

        self.etiqueta_unidad.config(
            text=f"APU-{self.partida_id:06d} | Unidad de partida: {unidad}"
        )

        # Actualiza la tabla de recursos y el costo
        # unitario correspondiente a la partida.

        self.cargar_detalle()

    # ==================================================
    # TABLA DE RECURSOS ASOCIADOS
    # ==================================================

    def crear_tabla(self, panel):

        # Crea el contenedor donde se mostrará la tabla
        # de recursos asociados a la partida seleccionada.

        contenedor = tk.Frame(
            panel,
            bg=COLOR_BLANCO
        )

        contenedor.pack(fill="both", expand=True)

        # Define las columnas que tendrá la tabla.
        # Cada columna representa un dato necesario
        # para consultar el análisis de precios unitarios.

        columnas = (
            "codigo",
            "nombre",
            "categoria",
            "unidad",
            "cantidad",
            "precio",
            "subtotal",
            "estado"
        )

        # Treeview permite representar los registros
        # recuperados desde SQLite mediante filas
        # y columnas.
        #
        # selectmode="browse" permite seleccionar
        # solamente un recurso a la vez.

        self.tabla = ttk.Treeview(
            contenedor,
            columns=columnas,
            show="headings",
            selectmode="browse"
        )

        # Define el título visible y el ancho inicial
        # de cada columna de la tabla.

        encabezados = [
            ("codigo", "Código", 95),
            ("nombre", "Recurso", 150),
            ("categoria", "Categoría", 110),
            ("unidad", "Unidad", 65),
            ("cantidad", "Cantidad", 80),
            ("precio", "Precio unit.", 110),
            ("subtotal", "Subtotal", 110),
            ("estado", "Estado", 75)
        ]

        for columna, titulo, ancho in encabezados:

            self.tabla.heading(
                columna,
                text=titulo
            )

            self.tabla.column(
                columna,
                width=ancho,
                minwidth=60,
                anchor="center"
            )

        # Las barras de desplazamiento permiten consultar
        # todos los recursos y columnas cuando el espacio
        # disponible en la ventana es insuficiente.

        barra_vertical = ttk.Scrollbar(
            contenedor,
            orient="vertical",
            command=self.tabla.yview
        )

        # Creamos la barra de desplazamiento (barra horizontal).
        barra_horizontal = ttk.Scrollbar(
            contenedor,
            orient="horizontal",
            command=self.tabla.xview
        )

        self.tabla.configure(
            yscrollcommand=barra_vertical.set,
            xscrollcommand=barra_horizontal.set
        )

        barra_vertical.pack(side="right", fill="y")
        barra_horizontal.pack(side="bottom", fill="x")

        self.tabla.pack(fill="both", expand=True)

        # Los recursos inactivos se muestran en gris.
        # No se eliminan automáticamente del APU,
        # ya que forman parte del análisis registrado.

        self.tabla.tag_configure(
            "inactivo",
            foreground=COLOR_TEXTO_SECUNDARIO,
            background="#EEEEEE"
        )

    # ==================================================
    # RESUMEN DEL COSTO UNITARIO
    # ==================================================

    def crear_resumen(self, panel):

        # Muestra la cantidad de recursos asociados
        # a la partida seleccionada.

        self.etiqueta_total_recursos = tk.Label(
            panel,
            text="Recursos asociados: 0",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        )

        self.etiqueta_total_recursos.pack(
            anchor="w",
            pady=(10, 5)
        )

        # Esta etiqueta mostrará una advertencia cuando
        # el APU contenga recursos que fueron desactivados
        # desde el maestro de recursos.

        self.etiqueta_advertencia = tk.Label(
            panel,
            text="",
            bg=COLOR_BLANCO,
            fg=COLOR_PRINCIPAL,
            font=FUENTE_NORMAL_NEGRITA
        )

        self.etiqueta_advertencia.pack(
            anchor="w",
            pady=(0, 5)
        )

        # Crea un panel independiente para destacar
        # visualmente el costo unitario de la partida.

        resumen = tk.Frame(
            panel,
            bg=COLOR_FONDO,
            padx=15,
            pady=12
        )

        resumen.pack(fill="x", pady=(5, 0))

        tk.Label(
            resumen,
            text="COSTO UNITARIO DIRECTO",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).pack(side="left")

        # Esta etiqueta se actualizará automáticamente
        # cada vez que se consulte o modifique el APU.

        self.etiqueta_costo = tk.Label(
            resumen,
            text="$ 0,00",
            bg=COLOR_FONDO,
            fg=COLOR_PRINCIPAL,
            font=("Arial", 18, "bold")
        )

        self.etiqueta_costo.pack(side="right")

    # ==================================================
    # FORMATO DE MONEDA
    # ==================================================

    def formatear_moneda(self, monto):

        # Convierte un valor numérico en un texto
        # con separadores de miles y decimales.
        #
        # Python utiliza inicialmente el formato
        # estadounidense: 70,000.00.
        #
        # Reemplazamos los separadores para utilizar
        # el formato chileno: 70.000,00.
        #
        # Esto solamente modifica la presentación,
        # no el valor almacenado en la base de datos.

        texto = f"{monto:,.2f}"

        texto = texto.replace(",", "_")
        texto = texto.replace(".", ",")
        texto = texto.replace("_", ".")

        return f"$ {texto}"

    # ==================================================
    # CARGA DE RECURSOS Y COSTOS
    # ==================================================

    def cargar_detalle(self):

        # Limpia las filas visibles de la tabla.
        # Esto evita mostrar recursos pertenecientes
        # a una partida seleccionada anteriormente.
        #
        # No elimina registros de SQLite.

        for registro in self.tabla.get_children():
            self.tabla.delete(registro)

        self.detalles.clear()

        # Restablece los indicadores antes de consultar
        # los datos de la partida seleccionada.

        self.etiqueta_total_recursos.config(
            text="Recursos asociados: 0"
        )

        self.etiqueta_advertencia.config(text="")

        self.etiqueta_costo.config(
            text=self.formatear_moneda(0)
        )

        # Si no existe una partida seleccionada,
        # mantiene la tabla vacía y finaliza el método.

        if self.partida_id is None:
            return

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Consulta los recursos asociados utilizando
            # el identificador real de la partida.

            datos = obtener_detalle_apu(
                self.partida_id
            )

            # Recupera el costo unitario calculado
            # mediante las funciones de base de datos.

            total = obtener_total_apu(
                self.partida_id
            )

        except sqlite3.Error:

            # Informa cuando ocurre un problema durante
            # la consulta, evitando mostrar un costo
            # igual a cero como si fuera un resultado válido.

            self.etiqueta_costo.config(
                text="No disponible"
            )

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Error de base de datos",
                "No fue posible consultar el detalle del APU."
            )

            return

        # Contador utilizado para identificar recursos
        # que fueron desactivados desde el catálogo.

        recursos_inactivos = 0

        for detalle in datos:

            # Recupera los diez campos entregados
            # por la función obtener_detalle_apu().

            (
                detalle_id,
                recurso_id,
                codigo,
                nombre,
                categoria,
                unidad,
                cantidad,
                precio,
                subtotal,
                activo
            ) = detalle

            # Conserva los datos de cada asociación
            # utilizando su identificador real.
            #
            # Esto permitirá editar cantidades o quitar
            # recursos sin modificar el registro original
            # del maestro de recursos.

            self.detalles[detalle_id] = detalle

            estado = "Activo" if activo == 1 else "Inactivo"

            if activo == 0:
                recursos_inactivos += 1

            # Inserta los datos recuperados en la tabla.
            #
            # iid relaciona la fila visible con el ID
            # de la asociación almacenada en SQLite.

            self.tabla.insert(
                "",
                "end",
                iid=str(detalle_id),
                values=(
                    codigo,
                    nombre,
                    categoria,
                    unidad,
                    str(cantidad).replace(".", ","),
                    self.formatear_moneda(precio),
                    self.formatear_moneda(subtotal),
                    estado
                ),
                tags=("inactivo",) if activo == 0 else ()
            )

        # Actualiza la cantidad de recursos asociados.

        self.etiqueta_total_recursos.config(
            text=f"Recursos asociados: {len(datos)}"
        )

        # Advierte al usuario cuando existen recursos
        # inactivos dentro del análisis.
        #
        # Estos recursos permanecen incluidos en el costo
        # hasta que el administrador quite su asociación.

        if recursos_inactivos > 0:

            self.etiqueta_advertencia.config(
                text=f"Advertencia: {recursos_inactivos} recurso(s) inactivo(s)."
            )

        # Muestra el costo unitario directo calculado
        # a partir de todos los recursos asociados.

        self.etiqueta_costo.config(
            text=self.formatear_moneda(total)
        )

    # ==================================================
    # BOTONES DE ADMINISTRACIÓN
    # ==================================================

    def crear_botones(self, panel):

        # Crea un contenedor horizontal para organizar
        # los botones de administración del APU.

        fila = tk.Frame(
            panel,
            bg=COLOR_BLANCO
        )

        fila.pack(fill="x", pady=(0, 15))

        # Cada botón contiene un texto visible y el
        # método encargado de realizar su operación.
        #
        # Estas operaciones modifican las asociaciones
        # del APU, no el maestro de recursos original.

        botones = [
            ("+ Agregar recurso", self.agregar_recurso),
            ("Editar cantidad", self.editar_cantidad),
            ("Quitar recurso", self.quitar_recurso)
        ]

        for texto, comando in botones:

            # Utilizamos los colores y fuentes corporativas
            # para mantener el diseño de los otros módulos.

            tk.Button(
                fila,
                text=texto,
                command=comando,
                bg=COLOR_PRINCIPAL,
                fg=COLOR_BLANCO,
                activebackground=COLOR_PRINCIPAL_ACTIVO,
                activeforeground=COLOR_BLANCO,
                font=FUENTE_NORMAL_NEGRITA,
                cursor="hand2",
                padx=10,
                pady=5
            ).pack(side="left", padx=(0, 8))

    # ==================================================
    # VALIDACIÓN DE PERMISOS
    # ==================================================

    def verificar_permiso(self):

        # Comprueba el rol del usuario antes de realizar
        # cualquier modificación sobre el APU.
        #
        # Ocultar los botones no es suficiente.
        # También debemos verificar los permisos
        # dentro de las operaciones de administración.

        if self.rol != "administrador":

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Acceso restringido",
                "No tiene permisos para modificar el APU."
            )

            return False

        # True indica que el usuario dispone
        # de permisos para continuar la operación.

        return True

    # ==================================================
    # VALIDACIÓN DE PARTIDA SELECCIONADA
    # ==================================================

    def verificar_partida(self):

        # Comprueba que exista una partida seleccionada
        # antes de agregar o modificar recursos.
        #
        # Esto evita realizar operaciones sin conocer
        # el identificador de la partida correspondiente.

        if self.partida_id is None:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "APU",
                "Debe seleccionar una partida."
            )

            return False

        return True

    # ==================================================
    # SELECCIÓN DE RECURSOS ASOCIADOS
    # ==================================================

    def obtener_seleccion(self):

        # Recupera la fila seleccionada por el usuario
        # dentro de la tabla de recursos asociados.

        seleccion = self.tabla.selection()

        # Si no existe una fila seleccionada,
        # informa al usuario y detiene la operación.
        #
        # Esto evita errores al intentar editar o quitar
        # un recurso que no ha sido seleccionado.

        if not seleccion:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "APU",
                "Debe seleccionar un recurso de la tabla."
            )

            return None

        # Convierte el identificador de la fila
        # en un número entero.
        #
        # Este identificador corresponde a la asociación
        # almacenada en la tabla apu_detalle.

        detalle_id = int(seleccion[0])

        # Recupera los datos completos de la asociación
        # desde el diccionario self.detalles.
        #
        # Así podemos obtener su cantidad, precio,
        # estado e identificador sin consultar nuevamente
        # la base de datos.

        return self.detalles.get(detalle_id)

    # ==================================================
    # AGREGAR RECURSOS AL APU
    # ==================================================

    def agregar_recurso(self):

        # Comprueba que el usuario tenga permisos
        # de Administración antes de continuar.

        if not self.verificar_permiso():
            return

        # Verifica que exista una partida seleccionada
        # a la cual se pueda asociar el recurso.

        if not self.verificar_partida():
            return

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Consulta los recursos activos disponibles
            # en el maestro de recursos.

            recursos = obtener_recursos_activos()

        except sqlite3.Error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Error de base de datos",
                "No fue posible consultar los recursos."
            )

            return

        # Obtiene los identificadores de los recursos
        # que ya se encuentran asociados al APU.
        #
        # Esto permite evitar asociaciones duplicadas.

        asociados = {
            detalle[1]
            for detalle in self.detalles.values()
        }

        # Filtra los recursos disponibles para mostrar
        # solamente aquellos que aún no están asociados
        # a la partida seleccionada.

        disponibles = [
            recurso
            for recurso in recursos
            if recurso[0] not in asociados
        ]

        # Si no existen recursos disponibles, informa
        # al usuario antes de abrir el formulario.

        if not disponibles:

            # Informamos al usuario del resultado de la operación.
            messagebox.showinfo(
                "APU",
                "No existen recursos activos disponibles "
                "para agregar a esta partida."
            )

            return

        # Abre el formulario utilizando únicamente
        # los recursos que pueden ser asociados.

        self.formulario_agregar_recurso(disponibles)

    # ==================================================
    # FORMULARIO PARA AGREGAR RECURSOS
    # ==================================================

    def formulario_agregar_recurso(self, recursos):

        # Toplevel crea una ventana secundaria
        # sin cerrar la pantalla principal del APU.

        formulario = tk.Toplevel(self.ventana)

        formulario.title("Agregar recurso al APU")
        formulario.geometry("500x420")
        formulario.resizable(False, False)
        formulario.configure(bg=COLOR_BLANCO)

        # Vincula el formulario con la ventana principal
        # e impide interactuar con otros módulos mientras
        # se realiza el registro.

        formulario.transient(self.ventana)
        formulario.grab_set()

        # Conserva el ID de la partida seleccionada
        # para utilizarlo al guardar la asociación.

        partida_id = self.partida_id

        # Muestra el nombre de la partida que se está
        # administrando actualmente.

        tk.Label(
            formulario,
            text=self.selector_partidas.get(),
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA,
            wraplength=450
        ).pack(padx=25, pady=(20, 15))

        tk.Label(
            formulario,
            text="Seleccionar recurso",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).pack(anchor="w", padx=25)

        # Diccionario que relaciona el texto visible
        # del selector con los datos reales del recurso.

        opciones = {}

        for recurso in recursos:

            recurso_id, codigo, nombre, categoria, unidad, precio = recurso

            texto = f"{codigo} - {nombre}"

            opciones[texto] = recurso

        # Lista desplegable de recursos disponibles.
        # readonly impide ingresar recursos inexistentes.

        selector = ttk.Combobox(
            formulario,
            values=list(opciones.keys()),
            state="readonly",
            font=FUENTE_ENTRADA
        )

        selector.pack(
            fill="x",
            padx=25,
            pady=(5, 10),
            ipady=4
        )

        # Etiquetas que mostrarán automáticamente
        # la unidad y el precio del recurso seleccionado.

        etiqueta_unidad = tk.Label(
            formulario,
            text="Unidad del recurso: -",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        )

        etiqueta_unidad.pack(anchor="w", padx=25)

        # Creamos la etiqueta (etiqueta precio).
        etiqueta_precio = tk.Label(
            formulario,
            text="Precio unitario: -",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        )

        etiqueta_precio.pack(
            anchor="w",
            padx=25,
            pady=(5, 15)
        )

        # Campo donde el administrador ingresará
        # la cantidad necesaria del recurso por cada
        # unidad de medida de la partida.

        tk.Label(
            formulario,
            text="Cantidad por unidad de partida",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).pack(anchor="w", padx=25)

        # Creamos el campo de entrada (entrada cantidad).
        entrada_cantidad = tk.Entry(
            formulario,
            font=FUENTE_ENTRADA
        )

        entrada_cantidad.pack(
            fill="x",
            padx=25,
            pady=(5, 5),
            ipady=4
        )

        tk.Label(
            formulario,
            text="Ejemplos: 1, 0,5 o 2,75",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        ).pack(anchor="w", padx=25)

        # Muestra una vista previa del subtotal
        # antes de guardar el recurso en SQLite.

        etiqueta_subtotal = tk.Label(
            formulario,
            text="Subtotal: $ 0,00",
            bg=COLOR_BLANCO,
            fg=COLOR_PRINCIPAL,
            font=("Arial", 13, "bold")
        )

        etiqueta_subtotal.pack(
            anchor="w",
            padx=25,
            pady=15
        )

        # ==================================================
        # ACTUALIZACIÓN AUTOMÁTICA DEL SUBTOTAL
        # ==================================================

        def actualizar_datos(event=None):

            # Recupera los datos originales del recurso
            # seleccionado en la lista desplegable.

            recurso = opciones.get(selector.get())

            # Comprobamos la condición requerida antes de continuar.
            if recurso is None:
                return

            unidad = recurso[4]
            precio = recurso[5]

            etiqueta_unidad.config(
                text=f"Unidad del recurso: {unidad}"
            )

            etiqueta_precio.config(
                text=f"Precio unitario: {self.formatear_moneda(precio)}"
            )

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                # Permite ingresar cantidades decimales
                # utilizando coma o punto.

                cantidad = float(
                    entrada_cantidad.get().strip().replace(",", ".")
                )

                # Comprueba que la cantidad sea positiva
                # y que corresponda a un número finito.

                if not math.isfinite(cantidad) or cantidad <= 0:
                    raise ValueError

                # Calcula el costo parcial del recurso.

                subtotal = cantidad * precio

                # Comprobamos la condición requerida antes de continuar.
                if not math.isfinite(subtotal):
                    raise ValueError

                etiqueta_subtotal.config(
                    text=f"Subtotal: {self.formatear_moneda(subtotal)}"
                )

            except (ValueError, OverflowError):

                # Si la cantidad es inválida o todavía
                # no se ha ingresado, no muestra un cálculo.

                etiqueta_subtotal.config(
                    text="Subtotal: -"
                )

        # Actualiza los datos cuando cambia el recurso
        # o cuando el usuario escribe una cantidad.

        selector.bind(
            "<<ComboboxSelected>>",
            actualizar_datos
        )

        # Asociamos el evento de la interfaz con su función de respuesta.
        entrada_cantidad.bind(
            "<KeyRelease>",
            actualizar_datos
        )

        # Selecciona automáticamente el primer recurso
        # disponible y muestra sus datos iniciales.

        selector.current(0)
        actualizar_datos()

        # ==================================================
        # GUARDAR LA ASOCIACIÓN
        # ==================================================

        def guardar():

            # Verifica nuevamente los permisos antes
            # de realizar una modificación en SQLite.

            if not self.verificar_permiso():
                return

            recurso = opciones.get(selector.get())

            # Comprobamos la condición requerida antes de continuar.
            if recurso is None:

                # Informamos al usuario del resultado de la operación.
                messagebox.showwarning(
                    "APU",
                    "Debe seleccionar un recurso.",
                    parent=formulario
                )

                return

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                # Convierte el texto ingresado en un
                # número decimal para realizar cálculos.

                cantidad = float(
                    entrada_cantidad.get().strip().replace(",", ".")
                )

                # Rechaza cantidades negativas, cero,
                # valores infinitos y valores no numéricos.

                if not math.isfinite(cantidad) or cantidad <= 0:
                    raise ValueError

                # Evita guardar cantidades cuyo subtotal
                # supere el rango numérico permitido.

                if not math.isfinite(cantidad * recurso[5]):
                    raise ValueError

            except (ValueError, OverflowError):

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Cantidad inválida",
                    "Ingrese una cantidad numérica positiva "
                    "que permita calcular un subtotal válido.",
                    parent=formulario
                )

                return

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                # Registra la asociación utilizando
                # el ID de la partida, el ID del recurso
                # y la cantidad ingresada.

                resultado = agregar_recurso_apu(
                    partida_id,
                    recurso[0],
                    cantidad
                )

            except sqlite3.Error:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Error de base de datos",
                    "No fue posible agregar el recurso al APU.",
                    parent=formulario
                )

                return

            # False indica que la base de datos rechazó
            # la asociación por duplicidad, inactividad
            # o porque alguno de los datos no es válido.

            if not resultado:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "No se pudo agregar",
                    "Verifique que el recurso y la partida "
                    "estén activos y que no exista una "
                    "asociación duplicada.",
                    parent=formulario
                )

                return

            # Informamos al usuario del resultado de la operación.
            messagebox.showinfo(
                "APU",
                "Recurso agregado correctamente.",
                parent=formulario
            )

            # Cierra el formulario y actualiza la tabla
            # junto con el costo unitario de la partida.

            formulario.destroy()
            self.cargar_detalle()

        # Botón que ejecuta las validaciones
        # y guarda la asociación en SQLite.

        tk.Button(
            formulario,
            text="Agregar recurso",
            command=guardar,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            activebackground=COLOR_PRINCIPAL_ACTIVO,
            activeforeground=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA,
            cursor="hand2"
        ).pack(
            fill="x",
            padx=25,
            pady=(0, 15),
            ipady=5
        )

    # ==================================================
    # EDICIÓN DE CANTIDADES
    # ==================================================

    def editar_cantidad(self):

        # Verifica que el usuario tenga permisos
        # para modificar los recursos asociados al APU.

        if not self.verificar_permiso():
            return

        # Comprueba que exista una partida seleccionada.

        if not self.verificar_partida():
            return

        # Recupera los datos del recurso seleccionado
        # dentro de la tabla de asociaciones.

        detalle = self.obtener_seleccion()

        # Comprobamos la condición requerida antes de continuar.
        if detalle is None:
            return

        # La posición 9 contiene el estado del recurso.
        #
        # Un recurso inactivo puede permanecer asociado
        # al APU, pero no se permite editar su cantidad
        # hasta que vuelva a estar activo.

        if detalle[9] == 0:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Recurso inactivo",
                "Debe activar el recurso desde el maestro "
                "de recursos antes de modificar su cantidad."
            )

            return

        # Abre el formulario utilizando los datos
        # actuales de la asociación seleccionada.

        self.formulario_editar_cantidad(detalle)

    # ==================================================
    # FORMULARIO PARA EDITAR CANTIDADES
    # ==================================================

    def formulario_editar_cantidad(self, detalle):

        # Recupera los diez campos correspondientes
        # a la asociación seleccionada.
        #
        # detalle_id identifica la asociación que
        # modificaremos dentro de la tabla apu_detalle.

        (
            detalle_id,
            recurso_id,
            codigo,
            nombre,
            categoria,
            unidad,
            cantidad_actual,
            precio,
            subtotal,
            activo
        ) = detalle

        # Crea una ventana secundaria para editar
        # exclusivamente la cantidad del recurso.

        formulario = tk.Toplevel(self.ventana)

        formulario.title("Editar cantidad del recurso")
        formulario.geometry("460x380")
        formulario.resizable(False, False)
        formulario.configure(bg=COLOR_BLANCO)

        # Impide cambiar de módulo mientras el usuario
        # se encuentra realizando la modificación.

        formulario.transient(self.ventana)
        formulario.grab_set()

        # Identifica la partida que se está administrando.

        tk.Label(
            formulario,
            text=self.selector_partidas.get(),
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA,
            wraplength=410
        ).pack(padx=25, pady=(20, 15))

        # Muestra el código y nombre del recurso.
        # Estos datos son informativos y no se modifican.

        tk.Label(
            formulario,
            text=f"{codigo} - {nombre}",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA,
            wraplength=410
        ).pack(anchor="w", padx=25)

        # Muestra la unidad de medida del recurso.

        tk.Label(
            formulario,
            text=f"Unidad del recurso: {unidad}",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        ).pack(anchor="w", padx=25, pady=(5, 0))

        # El precio se obtiene del maestro de recursos.
        # No se permite modificarlo desde este formulario.

        tk.Label(
            formulario,
            text=f"Precio unitario: {self.formatear_moneda(precio)}",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        ).pack(anchor="w", padx=25, pady=(5, 15))

        tk.Label(
            formulario,
            text="Cantidad por unidad de partida",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).pack(anchor="w", padx=25)

        # Campo que permite modificar la cantidad
        # registrada anteriormente.

        entrada_cantidad = tk.Entry(
            formulario,
            font=FUENTE_ENTRADA
        )

        entrada_cantidad.pack(
            fill="x",
            padx=25,
            pady=(5, 5),
            ipady=4
        )

        # Carga la cantidad actual dentro del campo.
        # Así el usuario puede conocer el valor anterior
        # antes de realizar cualquier modificación.

        entrada_cantidad.insert(
            0,
            str(cantidad_actual).replace(".", ",")
        )

        tk.Label(
            formulario,
            text="Ejemplos: 1, 0,5 o 2,75",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        ).pack(anchor="w", padx=25)

        # Muestra inicialmente el subtotal registrado.

        etiqueta_subtotal = tk.Label(
            formulario,
            text=f"Subtotal: {self.formatear_moneda(subtotal)}",
            bg=COLOR_BLANCO,
            fg=COLOR_PRINCIPAL,
            font=("Arial", 13, "bold")
        )

        etiqueta_subtotal.pack(
            anchor="w",
            padx=25,
            pady=15
        )

        # ==================================================
        # ACTUALIZACIÓN AUTOMÁTICA DEL SUBTOTAL
        # ==================================================

        def actualizar_subtotal(event=None):

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                # Convierte el texto ingresado en un
                # número decimal, aceptando coma o punto.

                cantidad = float(
                    entrada_cantidad.get().strip().replace(",", ".")
                )

                # Comprueba que la cantidad sea positiva
                # y que corresponda a un número finito.

                if not math.isfinite(cantidad) or cantidad <= 0:
                    raise ValueError

                # Calcula el nuevo subtotal utilizando
                # la cantidad ingresada y el precio actual.

                nuevo_subtotal = cantidad * precio

                # Comprobamos la condición requerida antes de continuar.
                if not math.isfinite(nuevo_subtotal):
                    raise ValueError

                etiqueta_subtotal.config(
                    text=f"Subtotal: {self.formatear_moneda(nuevo_subtotal)}"
                )

            except (ValueError, OverflowError):

                # Evita mostrar resultados incorrectos
                # cuando la cantidad ingresada es inválida.

                etiqueta_subtotal.config(
                    text="Subtotal: -"
                )

        # Actualiza el subtotal cada vez que el usuario
        # escribe o elimina caracteres en el campo.

        entrada_cantidad.bind(
            "<KeyRelease>",
            actualizar_subtotal
        )

        # ==================================================
        # GUARDAR LA NUEVA CANTIDAD
        # ==================================================

        def guardar():

            # Comprueba nuevamente los permisos antes
            # de modificar información en SQLite.

            if not self.verificar_permiso():
                return

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                cantidad = float(
                    entrada_cantidad.get().strip().replace(",", ".")
                )

                # Rechaza cantidades negativas, cero,
                # valores infinitos y datos no numéricos.

                if not math.isfinite(cantidad) or cantidad <= 0:
                    raise ValueError

                # Comprueba que el subtotal pueda
                # representarse como un número finito.

                if not math.isfinite(cantidad * precio):
                    raise ValueError

            except (ValueError, OverflowError):

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Cantidad inválida",
                    "Ingrese una cantidad numérica positiva "
                    "que permita calcular un subtotal válido.",
                    parent=formulario
                )

                return

            # Evita realizar una modificación innecesaria
            # cuando la cantidad no ha cambiado.

            if cantidad == cantidad_actual:

                # Informamos al usuario del resultado de la operación.
                messagebox.showinfo(
                    "APU",
                    "La cantidad no ha sido modificada.",
                    parent=formulario
                )

                return

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                # Actualiza exclusivamente la cantidad
                # de la asociación seleccionada.
                #
                # No modifica el precio ni los datos
                # originales del maestro de recursos.

                resultado = actualizar_cantidad_apu(
                    detalle_id,
                    cantidad
                )

            except sqlite3.Error:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Error de base de datos",
                    "No fue posible actualizar la cantidad.",
                    parent=formulario
                )

                return

            # Si SQLite rechaza la operación, informa
            # al usuario sin cerrar el formulario.

            if not resultado:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "No se pudo actualizar",
                    "Verifique que la asociación exista "
                    "y que la partida y el recurso estén activos.",
                    parent=formulario
                )

                return

            # Informamos al usuario del resultado de la operación.
            messagebox.showinfo(
                "APU",
                "Cantidad actualizada correctamente.",
                parent=formulario
            )

            # Cierra el formulario y actualiza la tabla
            # junto con el costo unitario de la partida.

            formulario.destroy()
            self.cargar_detalle()

        # Botón encargado de ejecutar las validaciones
        # y guardar la nueva cantidad en SQLite.

        tk.Button(
            formulario,
            text="Guardar cantidad",
            command=guardar,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            activebackground=COLOR_PRINCIPAL_ACTIVO,
            activeforeground=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA,
            cursor="hand2"
        ).pack(
            fill="x",
            padx=25,
            pady=(0, 15),
            ipady=5
        )

    # ==================================================
    # ELIMINACIÓN DE ASOCIACIONES DEL APU
    # ==================================================

    def quitar_recurso(self):

        # Comprueba que el usuario tenga permisos
        # de Administración antes de eliminar
        # una asociación del APU.

        if not self.verificar_permiso():
            return

        # Verifica que exista una partida seleccionada
        # sobre la cual realizar la operación.

        if not self.verificar_partida():
            return

        # Recupera los datos del recurso seleccionado
        # dentro de la tabla de asociaciones.

        detalle = self.obtener_seleccion()

        # Comprobamos la condición requerida antes de continuar.
        if detalle is None:
            return

        # Recupera el identificador de la asociación,
        # el código y el nombre del recurso.
        #
        # Utilizamos detalle_id porque necesitamos
        # eliminar únicamente la asociación del APU,
        # no el recurso original del catálogo.

        detalle_id = detalle[0]
        codigo = detalle[2]
        nombre = detalle[3]

        # Solicita confirmación antes de eliminar
        # la asociación seleccionada.
        #
        # Esto evita modificaciones accidentales
        # sobre el análisis de precios unitarios.

        confirmar = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Desea quitar el recurso {codigo} - {nombre} "
            "del APU seleccionado?\n\n"
            "El recurso permanecerá disponible "
            "en el maestro de recursos."
        )

        # Si el usuario selecciona No, finaliza
        # el método sin modificar la base de datos.

        if not confirmar:
            return

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Ejecuta la función encargada de eliminar
            # la asociación desde la tabla apu_detalle.
            #
            # El maestro de recursos y el maestro
            # de partidas permanecen intactos.

            resultado = eliminar_recurso_apu(
                detalle_id
            )

        except sqlite3.Error:

            # Controla posibles errores de SQLite
            # evitando que la aplicación se cierre.

            messagebox.showerror(
                "Error de base de datos",
                "No fue posible quitar el recurso del APU."
            )

            return

        # Comprueba si la eliminación fue realizada
        # correctamente en la base de datos.

        if not resultado:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "No se pudo eliminar",
                "La asociación no existe o no pudo eliminarse."
            )

            return

        # Actualiza la tabla y recalcula el costo
        # unitario sin incluir el recurso eliminado.

        self.cargar_detalle()

        # Informa al usuario que la operación
        # se realizó correctamente.

        messagebox.showinfo(
            "APU",
            "Recurso retirado correctamente del APU."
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

