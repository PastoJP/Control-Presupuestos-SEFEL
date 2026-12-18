
import tkinter as tk
from tkinter import ttk, messagebox
from .presentacion import error_consulta, restaurar_seleccion
import math
import sqlite3

# Importamos los colores y fuentes corporativas.
# Esto permite mantener el mismo diseño en todas las
# pantallas sin definir nuevamente los colores.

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

# Importamos las funciones que desarrollamos anteriormente.
# Estas permiten que la interfaz interactúe con SQLite
# sin tener que ejecutar instrucciones SQL directamente.

from .cliente_api import (
    agregar_recurso,
    obtener_recursos,
    actualizar_recurso,
    desactivar_recurso,
    activar_recurso,
    buscar_recursos
)


# Vista o componente ResourcesView del sistema.
class ResourcesView:

    # ==================================================
    # INICIALIZACIÓN DE LA PANTALLA
    # ==================================================

    def __init__(self, ventana, usuario, rol):

        # Conservamos la ventana, el usuario y su rol.
        # El rol es obligatorio para evitar que Gerencia
        # obtenga permisos de administrador al navegar.

        self.ventana = ventana
        self.usuario = usuario
        self.rol = rol

        # Diccionario que almacena temporalmente los recursos
        # consultados, utilizando su ID como identificador.

        self.recursos = {}

        # Categorías permitidas por la base de datos.

        self.categorias = (
            "Material",
            "Mano de obra",
            "Equipo",
            "Herramienta"
        )

        self.limpiar()
        self.crear_interfaz()
        from .sincronizacion import iniciar
        iniciar(self, lambda: self.cargar_recursos())

    def limpiar(self):

        # Elimina los elementos gráficos de la pantalla
        # anterior, sin cerrar la aplicación ni borrar datos.

        for widget in self.ventana.winfo_children():
            widget.destroy()

    # Creamos interfaz.
    def crear_interfaz(self):

        # Organiza la pantalla en tres secciones:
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
        # Se mantiene el diseño de las pantallas existentes.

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

        # El menú permite desplazarse entre los módulos
        # sin cerrar la sesión del usuario.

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

        opciones = [
            ("Obras", self.ir_obras),
            ("Recursos", None),
            ("Partidas", self.ir_partidas),
            ("APU", self.ir_apu),
            ("Presupuestos", self.ir_presupuestos),
            ("Gastos", self.ir_gastos),
            ("Comparar costos", self.ir_comparacion),
            ("Reportes", self.ir_reportes)
        ]

        for texto, comando in opciones:

            # Resalta Recursos porque corresponde
            # al módulo que se encuentra abierto.

            seleccionado = texto == "Recursos"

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
        # del usuario en la parte inferior del menú.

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

        # Este contenedor reúne el título, buscador,
        # botones de gestión y tabla de recursos.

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
            text="MAESTRO DE RECURSOS",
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
            text="Catálogo de materiales, mano de obra, equipos y herramientas",
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=FUENTE_NORMAL
        ).pack(anchor="w", pady=(0, 15))

        # Informa al usuario cuando solamente dispone
        # de permisos para consultar información.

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

        # Solo Administración puede visualizar los
        # botones que permiten modificar información.

        if self.rol == "administrador":
            self.crear_botones(panel)

        self.crear_tabla(panel)
        self.cargar_recursos()

    # ==================================================
    # BUSCADOR DE RECURSOS
    # ==================================================

    def crear_buscador(self, panel):

        tk.Label(
            panel,
            text="Buscar por código, nombre o categoría",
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
        self.entrada_busqueda.insert(0,FILTROS.get("recursos",""))
        self.entrada_busqueda.pack(
            fill="x",
            ipady=5,
            pady=(5, 15)
        )

        # KeyRelease ejecuta la búsqueda cada vez que
        # el usuario escribe o elimina un carácter.
        # Esto permite filtrar la tabla automáticamente.

        self.entrada_busqueda.bind(
            "<KeyRelease>",
            self.filtrar_recursos
        )

        self.filtro_estado=ttk.Combobox(panel,values=("Todos los estados","Activo","Inactivo"),state="readonly")
        self.filtro_estado.set(FILTROS.get("recursos_estado","Todos los estados"))
        self.filtro_estado.pack(anchor="w",pady=(0,5))
        self.filtro_estado.bind("<<ComboboxSelected>>", self.filtrar_recursos)

    # Filtramos recursos.
    def filtrar_recursos(self, event=None):

        # Obtiene el texto ingresado y actualiza la tabla
        # mostrando únicamente los recursos coincidentes.

        self.cargar_recursos()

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

        # Cada botón ejecuta una operación diferente
        # sobre los recursos almacenados.

        botones = [
            ("+ Nuevo recurso", self.nuevo_recurso),
            ("Editar", self.editar_recurso),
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
    # TABLA DE RECURSOS
    # ==================================================

    def crear_tabla(self, panel):

        # Treeview es un componente de Tkinter que
        # permite presentar información en filas y columnas.

        contenedor = tk.Frame(
            panel,
            bg=COLOR_BLANCO
        )

        contenedor.pack(fill="both", expand=True)

        columnas = (
            "codigo",
            "nombre",
            "categoria",
            "unidad",
            "precio",
            "estado"
        )

        # Creamos la tabla (tabla).
        self.tabla = ttk.Treeview(
            contenedor,
            columns=columnas,
            show="headings",
            selectmode="browse"
        )

        # Define el nombre visible y ancho de cada columna.

        encabezados = [
            ("codigo", "Código", 100),
            ("nombre", "Nombre", 170),
            ("categoria", "Categoría", 110),
            ("unidad", "Unidad", 75),
            ("precio", "Precio unitario", 110),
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
        # todos los registros aunque la ventana sea pequeña.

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

        # Los recursos inactivos se muestran en gris
        # para diferenciarlos visualmente de los activos.

        self.tabla.tag_configure(
            "inactivo",
            foreground=COLOR_TEXTO_SECUNDARIO,
            background="#EEEEEE"
        )

        # Creamos la etiqueta (etiqueta total).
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

    # Cargamos recursos.
    def cargar_recursos(self):

        # Elimina las filas visibles de la tabla.
        # Esto no elimina registros de SQLite.


        texto = self.entrada_busqueda.get().strip()
        from .interfaz_profesional import FILTROS
        FILTROS["recursos"]=texto

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Si existe texto, consulta las coincidencias.
            # Si está vacío, obtiene el catálogo completo.

            if texto:
                datos = buscar_recursos(texto)
            else:
                datos = obtener_recursos()

        except sqlite3.Error as error:
            return error_consulta(self, "Recursos", error)

        if getattr(self,"filtro_estado",None) is not None:
            estado_filtro=self.filtro_estado.get()
            FILTROS["recursos_estado"]=estado_filtro
            if estado_filtro in ("Activo","Inactivo"):
                datos=[r for r in datos if bool(r[-1])==(estado_filtro=="Activo")]
        seleccion = self.tabla.selection()
        for registro in self.tabla.get_children():
            self.tabla.delete(registro)
        self.recursos.clear()

        for recurso in datos:

            # Desempaqueta los siete campos recuperados
            # desde la tabla de recursos de SQLite.

            recurso_id, codigo, nombre, categoria, unidad, precio, activo = recurso

            self.recursos[recurso_id] = recurso

            estado = "Activo" if activo == 1 else "Inactivo"

            # Formatea el precio utilizando separadores
            # de miles y decimales habituales en Chile.

            precio_formato = f"{precio:,.2f}"
            precio_formato = precio_formato.translate(
                str.maketrans(",.", ".,")
            )

            # iid conserva el ID real de la base de datos.
            # Así podemos identificar correctamente el
            # recurso seleccionado al editarlo o desactivarlo.

            self.tabla.insert(
                "",
                "end",
                iid=str(recurso_id),
                values=(
                    codigo,
                    nombre,
                    categoria,
                    unidad,
                    f"$ {precio_formato}",
                    estado
                ),
                tags=("inactivo",) if activo == 0 else ()
            )

        self.etiqueta_total.config(
            text=f"Recursos mostrados: {len(datos)}" + (" — sin coincidencias" if not datos else "")
        )

        restaurar_seleccion(self.tabla, seleccion)
        return True

    # ==================================================
    # VALIDACIÓN DE PERMISOS Y SELECCIÓN
    # ==================================================

    def verificar_permiso(self):

        # Además de ocultar los botones, comprobamos
        # el rol antes de ejecutar cualquier modificación.
        # Solo Administración puede gestionar recursos.

        if self.rol != "administrador":

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Acceso restringido",
                "No tiene permisos para modificar recursos."
            )

            return False

        return True

    # Obtenemos seleccion.
    def obtener_seleccion(self):

        # Comprueba que exista una fila seleccionada
        # antes de intentar editar o cambiar su estado.

        seleccion = self.tabla.selection()

        # Comprobamos la condición requerida antes de continuar.
        if not seleccion:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Recursos",
                "Debe seleccionar un recurso de la tabla."
            )

            return None

        recurso_id = int(seleccion[0])

        return self.recursos.get(recurso_id)

    # ==================================================
    # REGISTRO Y EDICIÓN DE RECURSOS
    # ==================================================

    def nuevo_recurso(self):

        # Abre un formulario vacío para registrar
        # un nuevo recurso en el catálogo.

        if self.verificar_permiso():
            self.abrir_formulario()

    # Editamos recurso.
    def editar_recurso(self):

        # Recupera los datos del recurso seleccionado
        # y los carga en el formulario de edición.

        if not self.verificar_permiso():
            return

        # Obtenemos seleccion.
        recurso = self.obtener_seleccion()

        # Comprobamos la condición requerida antes de continuar.
        if recurso is not None:
            self.abrir_formulario(recurso)

    # Abrimos formulario.
    def abrir_formulario(self, recurso=None):

        # Toplevel crea una ventana secundaria sin cerrar
        # la pantalla principal de la aplicación.
        # El mismo formulario sirve para registrar y editar.

        formulario = tk.Toplevel(self.ventana)

        formulario.title(
            "Editar recurso" if recurso else "Nuevo recurso"
        )

        formulario.geometry("430x450")
        formulario.resizable(False, False)
        formulario.configure(bg=COLOR_BLANCO)

        # transient relaciona el formulario con la ventana
        # principal y grab_set evita interactuar con otras
        # pantallas mientras el formulario está abierto.

        formulario.transient(self.ventana)
        formulario.grab_set()

        campos = {}

        nombres = [
            ("codigo", "Código"),
            ("nombre", "Nombre *"),
            ("categoria", "Categoría *"),
            ("unidad", "Unidad de medida *"),
            ("precio", "Precio unitario *")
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

            if clave == "categoria":

                # readonly obliga a seleccionar una
                # categoría válida de la lista disponible.

                entrada = ttk.Combobox(
                    formulario,
                    values=self.categorias,
                    state="normal",
                    font=FUENTE_ENTRADA
                )

            else:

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

        # Si estamos editando, carga la información
        # existente para que el usuario pueda modificarla.

        if not recurso:
            campos["codigo"].insert(0, "AUTOMATICO")
        if recurso:

            campos["codigo"].insert(0, recurso[1])
            campos["nombre"].insert(0, recurso[2])
            campos["categoria"].set(recurso[3])
            campos["unidad"].insert(0, recurso[4])
            campos["precio"].insert(0, str(recurso[5]))

        else:
            campos["categoria"].current(0)

        tk.Label(
            formulario,
            text="Puede escribir una categoría nueva. Precio sin separadores de miles.",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=("Arial", 9)
        ).pack(anchor="w", padx=25, pady=5)

        # Esta función interna obtiene y valida los datos
        # del formulario antes de enviarlos a SQLite.

        campos["codigo"].configure(state="readonly")

        from .validaciones import texto, ErrorValidacion
        from .presentacion import numero_entrada
        from .interfaz_profesional import validar_en_campo, validar_formulario
        reglas={
            'nombre':lambda v:texto(v,"Nombre"),
            'categoria':lambda v:texto(v,"Categoría",100),
            'unidad':lambda v:texto(v,"Unidad",50),
            'precio':lambda v:numero_entrada(v,"Precio unitario")
        }
        for nombre_campo,regla in reglas.items():
            validar_en_campo(campos[nombre_campo],regla)
        campos["nombre"].focus_set()

        def guardar():

            # Comprobamos la condición requerida antes de continuar.
            if not self.verificar_permiso():
                return

            codigo = campos["codigo"].get().strip().upper()
            nombre = campos["nombre"].get().strip()
            categoria = campos["categoria"].get().strip()
            unidad = campos["unidad"].get().strip()
            precio_texto = campos["precio"].get().strip()

            try:
                validar_formulario(campos,reglas)
            except ErrorValidacion as error:
                messagebox.showwarning("Revise los datos",str(error),parent=formulario)
                return

            # El código es automático; identificar el campo vacío y llevar
            # el foco directamente a él evita mensajes poco útiles.
            for clave, valor, etiqueta in (("nombre", nombre, "nombre"), ("categoria", categoria, "categoría"),
                            ("unidad", unidad, "unidad de medida"), ("precio", precio_texto, "precio")):
                if not valor:
                    messagebox.showwarning("Datos incompletos",
                                           f"Complete el campo {etiqueta}.", parent=formulario)
                    campos[clave].focus_set()
                    return

            # Verifica que la categoría pertenezca
            # a las cuatro categorías permitidas.

            if not categoria or len(categoria) > 100:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Categoría inválida",
                    "Escriba una categoría de hasta 100 caracteres.",
                    parent=formulario
                )

                return

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                # Convierte el precio ingresado a un número.
                # Permite utilizar coma o punto decimal.

                precio = numero_entrada(precio_texto,"Precio unitario")

            except ValueError:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Precio inválido",
                    "El precio debe ser un valor numérico.",
                    parent=formulario
                )

                return

            # isfinite rechaza valores especiales como
            # infinito y NaN, que no representan precios.
            # También se impide registrar valores negativos.

            if not math.isfinite(precio) or precio < 0:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Precio inválido",
                    "Debe ingresar un precio válido y no negativo.",
                    parent=formulario
                )

                return

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                # Si existe un recurso seleccionado,
                # actualizamos sus datos mediante su ID.
                # De lo contrario, registramos uno nuevo.

                if recurso:

                    resultado = actualizar_recurso(
                        recurso[0],
                        codigo,
                        nombre,
                        categoria,
                        unidad,
                        precio
                    )

                else:

                    resultado = agregar_recurso(
                        codigo,
                        nombre,
                        categoria,
                        unidad,
                        precio
                    )

            except sqlite3.Error as error:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Error de base de datos",
                    f"No fue posible guardar el recurso: {error}",
                    parent=formulario
                )

                return

            # False indica que la operación no se realizó.
            # Puede ocurrir por un código duplicado u otra
            # restricción establecida en la base de datos.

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
                "Recursos",
                "El recurso se guardó correctamente.",
                parent=formulario
            )

            # Cierra el formulario y actualiza la tabla
            # para mostrar inmediatamente los cambios.

            formulario.destroy()
            self.cargar_recursos()

        tk.Button(
            formulario,
            text="Guardar recurso",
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

        # Solicita cambiar el estado del recurso a inactivo.

        self.cambiar_estado(0)

    def activar(self):

        # Solicita cambiar el estado del recurso a activo.

        self.cambiar_estado(1)

    # Cambiamos estado.
    def cambiar_estado(self, nuevo_estado):

        # Centraliza las operaciones de cambio de estado
        # para evitar repetir las mismas validaciones.

        if not self.verificar_permiso():
            return

        # Obtenemos seleccion.
        recurso = self.obtener_seleccion()

        # Comprobamos la condición requerida antes de continuar.
        if recurso is None:
            return

        recurso_id = recurso[0]
        nombre = recurso[2]
        estado_actual = recurso[6]

        # Evita realizar una operación innecesaria si
        # el recurso ya posee el estado solicitado.

        if estado_actual == nuevo_estado:

            # Informamos al usuario del resultado de la operación.
            messagebox.showinfo(
                "Recursos",
                "El recurso ya se encuentra en ese estado."
            )

            return

        accion = "activar" if nuevo_estado == 1 else "desactivar"

        # Solicita confirmación antes de modificar
        # la disponibilidad del recurso.

        confirmar = messagebox.askyesno(
            "Confirmar operación",
            f"¿Desea {accion} el recurso {nombre}?"
        )

        # Comprobamos la condición requerida antes de continuar.
        if not confirmar:
            return

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            if nuevo_estado == 1:
                resultado = activar_recurso(recurso_id)
            else:
                resultado = desactivar_recurso(recurso_id)

        except sqlite3.Error as error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Recursos",
                f"No fue posible modificar el estado: {error}"
            )

            return

        if resultado:

            self.cargar_recursos()

            # Informamos al usuario del resultado de la operación.
            messagebox.showinfo(
                "Recursos",
                "Estado actualizado correctamente."
            )

        else:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Recursos",
                "No fue posible actualizar el recurso."
            )

    # ==================================================
    # NAVEGACIÓN ENTRE MÓDULOS
    # ==================================================

    # Las importaciones se realizan dentro de cada función
    # para evitar importaciones circulares entre pantallas.
    # Siempre se conserva el usuario y su rol original.

    def ir_obras(self):

        from .main_view import MainView

        MainView(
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

        # Abrimos la pantalla utilizando la misma ventana
        # y conservando los datos de la sesión actual.
        # Esto permite mantener los permisos del usuario
        # durante la navegación entre módulos.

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

