
import tkinter as tk
from tkinter import ttk, messagebox
from .presentacion import error_consulta, restaurar_seleccion
import sqlite3

# Importamos los colores y fuentes corporativas.
# Esto permite mantener el mismo diseño visual
# utilizado en los demás módulos de SEFEL.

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

# Importamos las funciones del maestro de partidas.
# Estas permiten consultar y modificar la información
# de SQLite sin escribir instrucciones SQL en la interfaz.

from .cliente_api import (
    agregar_partida,
    obtener_partidas,
    actualizar_partida,
    desactivar_partida,
    activar_partida,
    buscar_partidas
)


# Vista o componente PartidasView del sistema.
class PartidasView:

    # ==================================================
    # INICIALIZACIÓN DE LA PANTALLA
    # ==================================================

    def __init__(self, ventana, usuario, rol):

        # Conservamos los datos de la sesión actual.
        # El rol es obligatorio para mantener los permisos
        # originales del usuario durante la navegación.

        self.ventana = ventana
        self.usuario = usuario
        self.rol = rol

        # Diccionario que almacena temporalmente las partidas
        # consultadas, utilizando su ID como identificador.
        # Facilita recuperar los datos de la fila seleccionada.

        self.partidas = {}

        self.limpiar()
        self.crear_interfaz()
        from .sincronizacion import iniciar
        iniciar(self, lambda: self.cargar_partidas())

    def limpiar(self):

        # Elimina los elementos gráficos de la pantalla
        # anterior sin cerrar la aplicación ni borrar datos.

        for widget in self.ventana.winfo_children():
            widget.destroy()

    # Creamos interfaz.
    def crear_interfaz(self):

        # Divide la interfaz en tres secciones:
        # barra superior, menú lateral y contenido principal.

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
        # Conserva el diseño de las pantallas anteriores.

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
        ).pack(side="left", padx=25)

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

        # Permite navegar entre los diferentes módulos
        # sin necesidad de volver a iniciar sesión.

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
        # y la función encargada de abrir su pantalla.
        # Partidas utiliza None porque ya está abierto.

        opciones = [
            ("Obras", self.ir_obras),
            ("Recursos", self.ir_recursos),
            ("Partidas", None),
            ("APU", self.ir_apu),
            ("Presupuestos", self.ir_presupuestos),
            ("Gastos", self.ir_gastos),
            ("Comparar costos", self.ir_comparacion),
            ("Reportes", self.ir_reportes)
        ]

        for texto, comando in opciones:

            # Resalta visualmente el módulo seleccionado.

            seleccionado = texto == "Partidas"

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

        # Mantiene los datos del usuario y el botón
        # de cierre de sesión al final del menú.

        tk.Frame(
            menu,
            bg=COLOR_BLANCO
        ).pack(fill="both", expand=True)

        tk.Frame(
            menu,
            bg=COLOR_LINEA,
            height=1
        ).pack(fill="x", padx=15)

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
    # CONTENIDO PRINCIPAL
    # ==================================================

    def crear_contenido(self, cuerpo):

        # Contenedor principal que reúne el título,
        # buscador, botones de gestión y tabla de partidas.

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
            text="MAESTRO DE PARTIDAS",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO,
            font=FUENTE_TITULO
        ).pack(anchor="w")

        tk.Frame(
            contenido,
            bg=COLOR_LINEA,
            height=2
        ).pack(fill="x", pady=(8, 8))

        tk.Label(
            contenido,
            text="Catálogo de actividades constructivas",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        ).pack(anchor="w", pady=(0, 15))

        # Informa cuando el usuario no dispone
        # de permisos para modificar información.

        if self.rol != "administrador":

            tk.Label(
                contenido,
                text="Modo consulta - Gerencia",
                bg=COLOR_FONDO,
                fg=COLOR_TEXTO_SECUNDARIO,
                font=FUENTE_NORMAL_NEGRITA
            ).pack(anchor="w", pady=(0, 10))

        # Creamos el contenedor (panel).
        panel = tk.Frame(
            contenido,
            bg=COLOR_BLANCO,
            bd=1,
            relief="solid",
            padx=15,
            pady=15
        )

        panel.pack(fill="both", expand=True)

        self.crear_buscador(panel)

        # Los botones de gestión solamente se muestran
        # cuando el usuario pertenece a Administración.

        if self.rol == "administrador":
            self.crear_botones(panel)

        self.crear_tabla(panel)
        self.cargar_partidas()

    # ==================================================
    # BUSCADOR DE PARTIDAS
    # ==================================================

    def crear_buscador(self, panel):

        tk.Label(
            panel,
            text="Buscar por código, nombre o descripción",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).pack(anchor="w")

        # Creamos el campo de entrada (entrada busqueda).
        self.entrada_busqueda = tk.Entry(
            panel,
            font=FUENTE_ENTRADA
        )

        from .interfaz_profesional import FILTROS
        self.entrada_busqueda.insert(0,FILTROS.get("partidas",""))
        self.entrada_busqueda.pack(
            fill="x",
            ipady=5,
            pady=(5, 15)
        )

        # KeyRelease actualiza los resultados cada vez
        # que el usuario escribe o elimina un carácter.

        self.entrada_busqueda.bind(
            "<KeyRelease>",
            self.filtrar_partidas
        )

        self.filtro_estado=ttk.Combobox(panel,values=("Todos los estados","Activo","Inactivo"),state="readonly")
        self.filtro_estado.set(FILTROS.get("partidas_estado","Todos los estados"))
        self.filtro_estado.pack(anchor="w",pady=(0,5))
        self.filtro_estado.bind("<<ComboboxSelected>>", self.filtrar_partidas)

    # Filtramos partidas.
    def filtrar_partidas(self, event=None):

        # Actualiza la tabla utilizando el texto
        # ingresado en el campo de búsqueda.

        self.cargar_partidas()

    # ==================================================
    # BOTONES DE ADMINISTRACIÓN
    # ==================================================

    def crear_botones(self, panel):

        # Creamos el contenedor (fila).
        fila = tk.Frame(
            panel,
            bg=COLOR_BLANCO
        )

        fila.pack(fill="x", pady=(0, 15))

        # Cada botón está asociado a una función
        # que realiza una operación sobre las partidas.

        botones = [
            ("+ Nueva partida", self.nueva_partida),
            ("Editar", self.editar_partida),
            ("Desactivar", self.desactivar),
            ("Activar", self.activar)
        ]

        for texto, comando in botones:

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
    # TABLA DE PARTIDAS
    # ==================================================

    def crear_tabla(self, panel):

        # Treeview permite mostrar los registros
        # de SQLite mediante filas y columnas.

        contenedor = tk.Frame(
            panel,
            bg=COLOR_BLANCO
        )

        contenedor.pack(fill="both", expand=True)

        columnas = (
            "codigo",
            "nombre",
            "descripcion",
            "unidad",
            "estado"
        )

        # Creamos la tabla (tabla).
        self.tabla = ttk.Treeview(
            contenedor,
            columns=columnas,
            show="headings",
            selectmode="browse"
        )

        # Define el título visible y el ancho
        # inicial de cada columna de la tabla.

        encabezados = [
            ("codigo", "Código", 100),
            ("nombre", "Nombre", 180),
            ("descripcion", "Descripción", 220),
            ("unidad", "Unidad", 75),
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
        # los registros cuando la ventana es pequeña
        # o cuando existen muchas partidas almacenadas.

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

        # Las partidas inactivas se muestran en gris
        # para distinguirlas de las partidas activas.

        self.tabla.tag_configure(
            "inactivo",
            foreground=COLOR_TEXTO_SECUNDARIO,
            background="#EEEEEE"
        )

        # Etiqueta que indica la cantidad de partidas
        # que se encuentran visibles en la tabla.

        self.etiqueta_total = tk.Label(
            panel,
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        )

        self.etiqueta_total.pack(
            anchor="w",
            pady=(10, 0)
        )

    # Cargamos partidas.
    def cargar_partidas(self):

        # Obtiene el texto ingresado en el buscador.
        # strip elimina espacios innecesarios.

        texto = self.entrada_busqueda.get().strip()
        from .interfaz_profesional import FILTROS
        FILTROS["partidas"]=texto

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Si existe texto, busca coincidencias.
            # De lo contrario, consulta todas las partidas.

            if texto:
                datos = buscar_partidas(texto)
            else:
                datos = obtener_partidas()

        except sqlite3.Error as error:
            return error_consulta(self, "Partidas", error)

        if getattr(self,"filtro_estado",None) is not None:
            estado_filtro=self.filtro_estado.get()
            FILTROS["partidas_estado"]=estado_filtro
            if estado_filtro in ("Activo","Inactivo"):
                datos=[r for r in datos if bool(r[-1])==(estado_filtro=="Activo")]
        seleccion = self.tabla.selection()
        for registro in self.tabla.get_children():
            self.tabla.delete(registro)
        self.partidas.clear()

        for partida in datos:

            # Desempaqueta los seis campos recuperados
            # desde la tabla partidas de SQLite.

            partida_id, codigo, nombre, descripcion, unidad, activo = partida

            # Conserva los datos utilizando su ID real.

            self.partidas[partida_id] = partida

            estado = "Activo" if activo == 1 else "Inactivo"

            # iid permite relacionar cada fila visible
            # con el identificador real de SQLite.
            # Así se modifica únicamente la partida elegida.

            self.tabla.insert(
                "",
                "end",
                iid=str(partida_id),
                values=(
                    codigo,
                    nombre,
                    descripcion,
                    unidad,
                    estado
                ),
                tags=("inactivo",) if activo == 0 else ()
            )

        self.etiqueta_total.config(
            text=f"Partidas mostradas: {len(datos)}" + (" — sin coincidencias" if not datos else "")
        )

        restaurar_seleccion(self.tabla, seleccion)
        return True

    # ==================================================
    # VALIDACIÓN DE PERMISOS Y SELECCIÓN
    # ==================================================

    def verificar_permiso(self):

        # Además de ocultar los botones de gestión,
        # comprueba el rol antes de modificar información.
        # Solo Administración puede gestionar partidas.

        if self.rol != "administrador":

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Acceso restringido",
                "No tiene permisos para modificar partidas."
            )

            return False

        return True

    # Obtenemos seleccion.
    def obtener_seleccion(self):

        # Comprueba que el usuario haya seleccionado
        # una partida antes de editarla o desactivarla.

        seleccion = self.tabla.selection()

        # Comprobamos la condición requerida antes de continuar.
        if not seleccion:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Partidas",
                "Debe seleccionar una partida de la tabla."
            )

            return None

        partida_id = int(seleccion[0])

        return self.partidas.get(partida_id)

    # ==================================================
    # REGISTRO Y EDICIÓN DE PARTIDAS
    # ==================================================

    def nueva_partida(self):

        # Abre un formulario vacío para registrar
        # una nueva actividad constructiva.

        if self.verificar_permiso():
            self.abrir_formulario()

    # Editamos partida.
    def editar_partida(self):

        # Recupera los datos de la partida seleccionada
        # y los carga en el formulario de edición.

        if not self.verificar_permiso():
            return

        # Obtenemos seleccion.
        partida = self.obtener_seleccion()

        # Comprobamos la condición requerida antes de continuar.
        if partida is not None:
            self.abrir_formulario(partida)

    # Abrimos formulario.
    def abrir_formulario(self, partida=None):

        # Toplevel crea una ventana secundaria.
        # El mismo formulario permite registrar y editar,
        # evitando duplicar el código de ambas operaciones.

        formulario = tk.Toplevel(self.ventana)

        formulario.title(
            "Editar partida" if partida else "Nueva partida"
        )

        formulario.geometry("430x390")
        formulario.resizable(False, False)
        formulario.configure(bg=COLOR_BLANCO)

        # transient vincula el formulario con la ventana
        # principal y grab_set evita interactuar con otros
        # módulos mientras el formulario está abierto.

        formulario.transient(self.ventana)
        formulario.grab_set()

        campos = {}

        # Define los campos que podrá ingresar el usuario.
        # La descripción es opcional, mientras que código,
        # nombre y unidad de medida son obligatorios.

        nombres = [
            ("codigo", "Código"),
            ("nombre", "Nombre *"),
            ("descripcion", "Descripción (opcional)"),
            ("unidad", "Unidad de medida *")
        ]

        for clave, titulo in nombres:

            tk.Label(
                formulario,
                text=titulo,
                bg=COLOR_BLANCO,
                fg=COLOR_TEXTO,
                font=FUENTE_NORMAL_NEGRITA
            ).pack(
                anchor="w",
                padx=25,
                pady=(10, 2)
            )

            # Creamos el campo de entrada (entrada).
            entrada = tk.Entry(
                formulario,
                font=FUENTE_ENTRADA
            )

            entrada.pack(
                fill="x",
                padx=25,
                ipady=3
            )

            campos[clave] = entrada

        # Si estamos editando una partida, recuperamos
        # sus datos para mostrarlos en el formulario.

        if not partida:
            campos["codigo"].insert(0, "AUTOMATICO")
        if partida:

            campos["codigo"].insert(0, partida[1])
            campos["nombre"].insert(0, partida[2])
            campos["descripcion"].insert(0, partida[3])
            campos["unidad"].insert(0, partida[4])

        tk.Label(
            formulario,
            text="Ejemplos de unidad: m2, m3, ml, unidad.",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=("Arial", 9)
        ).pack(anchor="w", padx=25, pady=5)

        # Esta función interna recupera y valida los datos
        # antes de enviarlos a la base de datos SQLite.

        campos["codigo"].configure(state="readonly")

        from .validaciones import texto, ErrorValidacion
        from .presentacion import numero_entrada
        from .interfaz_profesional import validar_en_campo, validar_formulario
        reglas={
            'nombre':lambda v:texto(v,"Nombre"),
            'descripcion':lambda v:texto(v,"Descripción",1000,True,True),
            'unidad':lambda v:texto(v,"Unidad",50)
        }
        for nombre_campo,regla in reglas.items():
            validar_en_campo(campos[nombre_campo],regla)
        campos["nombre"].focus_set()

        def guardar():

            # Comprobamos la condición requerida antes de continuar.
            if not self.verificar_permiso():
                return

            try:
                validar_formulario(campos,reglas)
            except ErrorValidacion as error:
                messagebox.showwarning("Revise los datos",str(error),parent=formulario)
                return

            # upper convierte el código a mayúsculas
            # para mantener un formato uniforme.
            # strip elimina espacios al inicio y al final.

            codigo = campos["codigo"].get().strip().upper()
            nombre = campos["nombre"].get().strip()
            descripcion = campos["descripcion"].get().strip()
            unidad = campos["unidad"].get().strip()

            # El código es automático; identificar el campo vacío y llevar
            # el foco directamente a él evita mensajes poco útiles.
            for clave, valor, etiqueta in (("nombre", nombre, "nombre"), ("unidad", unidad, "unidad de medida")):
                if not valor:
                    messagebox.showwarning("Datos incompletos",
                                           f"Complete el campo {etiqueta}.", parent=formulario)
                    campos[clave].focus_set()
                    return

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                # Si existe una partida seleccionada,
                # modifica sus datos mediante su ID.
                # De lo contrario, registra una nueva.

                if partida:

                    resultado = actualizar_partida(
                        partida[0],
                        codigo,
                        nombre,
                        descripcion,
                        unidad
                    )

                else:

                    resultado = agregar_partida(
                        codigo,
                        nombre,
                        descripcion,
                        unidad
                    )

            except sqlite3.Error as error:

                # Controla errores relacionados con SQLite
                # evitando que la aplicación se cierre.

                messagebox.showerror(
                    "Error de base de datos",
                    f"No fue posible guardar la partida: {error}",
                    parent=formulario
                )

                return

            # False indica que la operación no se realizó.
            # Puede deberse a un código duplicado,
            # un registro inexistente o datos inválidos.

            if not resultado:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "No se pudo guardar",
                    "Verifique que el código no esté duplicado "
                    "y que los datos sean válidos.",
                    parent=formulario
                )

                return

            # Informamos al usuario del resultado de la operación.
            messagebox.showinfo(
                "Partidas",
                "La partida se guardó correctamente.",
                parent=formulario
            )

            # Cierra el formulario y actualiza la tabla
            # para mostrar los cambios realizados.

            formulario.destroy()
            self.cargar_partidas()

        tk.Button(
            formulario,
            text="Guardar partida",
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
            pady=15,
            ipady=5
        )

    # ==================================================
    # ACTIVACIÓN Y DESACTIVACIÓN
    # ==================================================

    def desactivar(self):

        # Solicita cambiar el estado de la partida a 0,
        # lo que representa una partida inactiva.

        self.cambiar_estado(0)

    def activar(self):

        # Solicita cambiar el estado de la partida a 1,
        # lo que representa una partida activa.

        self.cambiar_estado(1)

    # Cambiamos estado.
    def cambiar_estado(self, nuevo_estado):

        # Centraliza ambas operaciones para evitar
        # repetir las mismas validaciones y mensajes.

        if not self.verificar_permiso():
            return

        # Obtenemos seleccion.
        partida = self.obtener_seleccion()

        # Comprobamos la condición requerida antes de continuar.
        if partida is None:
            return

        partida_id = partida[0]
        nombre = partida[2]
        estado_actual = partida[5]

        # Evita modificar una partida que ya posee
        # el estado solicitado por el usuario.

        if estado_actual == nuevo_estado:

            # Informamos al usuario del resultado de la operación.
            messagebox.showinfo(
                "Partidas",
                "La partida ya se encuentra en ese estado."
            )

            return

        accion = "activar" if nuevo_estado == 1 else "desactivar"

        # Solicita confirmación antes de modificar
        # la disponibilidad de una partida constructiva.

        confirmar = messagebox.askyesno(
            "Confirmar operación",
            f"¿Desea {accion} la partida {nombre}?"
        )

        # Comprobamos la condición requerida antes de continuar.
        if not confirmar:
            return

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Ejecuta la función correspondiente.
            # No elimina registros permanentemente,
            # conservando su información para futuros APU.

            if nuevo_estado == 1:
                resultado = activar_partida(partida_id)
            else:
                resultado = desactivar_partida(partida_id)

        except sqlite3.Error as error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Partidas",
                f"No fue posible modificar el estado: {error}"
            )

            return

        if resultado:

            self.cargar_partidas()

            # Informamos al usuario del resultado de la operación.
            messagebox.showinfo(
                "Partidas",
                "Estado actualizado correctamente."
            )

        else:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Partidas",
                "No fue posible actualizar la partida."
            )

    # ==================================================
    # NAVEGACIÓN ENTRE MÓDULOS
    # ==================================================

    # Las importaciones se realizan dentro de cada función
    # para evitar importaciones circulares entre pantallas.
    # Se conserva siempre el usuario y su rol original.

    def ir_obras(self):

        from .main_view import MainView

        MainView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Abrimos la vista de recursos.
    def ir_recursos(self):

        from .resources_view import ResourcesView

        ResourcesView(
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

    # Cerramos sesion.
    def cerrar_sesion(self):

        # Elimina la interfaz actual y devuelve al usuario
        # a la pantalla de inicio de sesión.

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

