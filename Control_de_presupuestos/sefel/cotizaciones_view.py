import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
from .pdf_cotizacion import generar_pdf_cotizacion

from . import cliente_api as api
from .styles import *


# Vista o componente CotizacionesView del sistema.
# Agrupa el estado y las operaciones de CotizacionesView dentro del módulo cotizaciones_view.
class CotizacionesView:

    # Inicializa el estado de la instancia con los argumentos recibidos antes de utilizar sus métodos.
    def __init__(self, ventana, usuario, rol):
        """
        Recibe la ventana principal, el usuario autenticado
        y su rol para controlar los permisos de la interfaz.
        """

        self.ventana = ventana
        self.usuario = usuario
        self.rol = rol

        self.es_admin = rol == "administrador"
        self.cotizacion_id = None
        self.estado = None

        self.construir_interfaz()
        self.cargar_cotizaciones()

        # Utilizamos el mecanismo de sincronización existente
        # para actualizar los datos cuando otro cliente los modifica.
        from .sincronizacion import iniciar

        iniciar(self, self.cargar_cotizaciones)

    # ======================================================
    # CONSTRUCCIÓN DE LA INTERFAZ
    # ======================================================

    def construir_interfaz(self):

        # Limpiamos la ventana para mostrar el nuevo módulo.
        for widget in self.ventana.winfo_children():
            widget.destroy()

        self.ventana.configure(bg=COLOR_FONDO)

        # Barra superior con los colores corporativos de SEFEL.
        cabecera = tk.Frame(
            self.ventana,
            bg=COLOR_PRINCIPAL,
            height=55
        )
        cabecera.pack(fill="x")

        tk.Label(
            cabecera,
            text="SEFEL | Gestión de cotizaciones",
            font=FUENTE_TITULO,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO
        ).pack(side="left", padx=20, pady=15)

        tk.Button(
            cabecera,
            text="Volver a presupuestos",
            command=self.volver,
            font=FUENTE_NORMAL
        ).pack(side="right", padx=15)

        # Creamos el contenedor (contenido).
        contenido = tk.Frame(
            self.ventana,
            bg=COLOR_FONDO
        )
        contenido.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=10
        )

        # Botones generales del módulo.
        acciones = tk.Frame(contenido, bg=COLOR_FONDO)
        acciones.pack(fill="x", pady=5)

        if self.es_admin:

            tk.Button(
                acciones,
                text="Nueva cotización",
                command=self.nueva_cotizacion,
                bg=COLOR_PRINCIPAL,
                fg=COLOR_BLANCO
            ).pack(side="left", padx=3)

            tk.Button(
                acciones,
                text="Editar antecedentes",
                command=self.editar_cotizacion
            ).pack(side="left", padx=3)

        tk.Button(
            acciones,
            text="Actualizar",
            command=self.cargar_cotizaciones
        ).pack(side="left", padx=3)

        # Disponible para Administración y Gerencia,
        # ya que exportar no modifica los datos.
        tk.Button(
            acciones,
            text="Exportar PDF",
            command=self.exportar_pdf,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO
        ).pack(side="left", padx=3)


        # Tabla principal de cotizaciones.
        columnas = (
            "id",
            "cliente",
            "proyecto",
            "fecha",
            "estado"
        )

        # Creamos la tabla (tabla).
        self.tabla = ttk.Treeview(
            contenido,
            columns=columnas,
            show="headings",
            height=5,
            selectmode="browse"
        )

        encabezados = (
            "N.º",
            "Cliente",
            "Proyecto",
            "Fecha",
            "Estado"
        )

        anchos = (65, 180, 250, 100, 130)

        for columna, titulo, ancho in zip(
            columnas, encabezados, anchos
        ):
            self.tabla.heading(columna, text=titulo)
            self.tabla.column(columna, width=ancho)

        self.tabla.pack(fill="x", pady=5)

        # Al seleccionar una cotización se carga su detalle.
        self.tabla.bind(
            "<<TreeviewSelect>>",
            self.seleccionar_cotizacion
        )

        tk.Label(
            contenido,
            text="Detalle de partidas",
            font=FUENTE_SUBTITULO,
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO
        ).pack(anchor="w", pady=5)

        # Acciones para modificar las partidas de una cotización.
        acciones_detalle = tk.Frame(
            contenido,
            bg=COLOR_FONDO
        )
        acciones_detalle.pack(fill="x")

        if self.es_admin:

            tk.Button(
                acciones_detalle,
                text="Agregar partida",
                command=self.agregar_partida
            ).pack(side="left", padx=3)

            tk.Button(
                acciones_detalle,
                text="Editar cantidad",
                command=self.editar_cantidad
            ).pack(side="left", padx=3)

            tk.Button(
                acciones_detalle,
                text="Quitar partida",
                command=self.quitar_partida
            ).pack(side="left", padx=3)

        # Tabla que muestra las partidas y sus costos.
        columnas_detalle = (
            "codigo",
            "nombre",
            "unidad",
            "cantidad",
            "precio",
            "subtotal"
        )

        # Creamos la tabla (tabla detalle).
        self.tabla_detalle = ttk.Treeview(
            contenido,
            columns=columnas_detalle,
            show="headings",
            height=6,
            selectmode="browse"
        )

        titulos = (
            "Código",
            "Partida",
            "Unidad",
            "Cantidad",
            "Precio unitario",
            "Subtotal"
        )

        anchos = (90, 240, 70, 85, 120, 120)

        for columna, titulo, ancho in zip(
            columnas_detalle, titulos, anchos
        ):
            self.tabla_detalle.heading(
                columna, text=titulo
            )
            self.tabla_detalle.column(
                columna, width=ancho
            )

        self.tabla_detalle.pack(
            fill="both",
            expand=True,
            pady=5
        )

        # Resumen económico de la cotización seleccionada.
        self.resumen = tk.Label(
            contenido,
            text="Seleccione una cotización.",
            font=FUENTE_NORMAL_NEGRITA,
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO,
            justify="left"
        )

        self.resumen.pack(anchor="e", pady=5)

        # Botones para controlar el ciclo de vida.
        estados = tk.Frame(contenido, bg=COLOR_FONDO)
        estados.pack(fill="x", pady=5)

        if self.es_admin:

            tk.Button(
                estados,
                text="Emitir",
                command=lambda: self.cambiar_estado("Emitido")
            ).pack(side="left", padx=3)

            tk.Button(
                estados,
                text="Aprobar",
                bg="#2E7D32",
                fg=COLOR_BLANCO,
                command=lambda: self.cambiar_estado("Aprobado")
            ).pack(side="left", padx=3)

            tk.Button(
                estados,
                text="No aplica",
                bg=COLOR_PRINCIPAL,
                fg=COLOR_BLANCO,
                command=lambda: self.cambiar_estado("No aplica")
            ).pack(side="left", padx=3)

        tk.Button(
            estados,
            text="Cerrar sesión",
            command=self.cerrar_sesion
        ).pack(side="right", padx=3)

    # ======================================================
    # FORMATO DE MONEDA
    # ======================================================

    def moneda(self, valor):
        """
        Formatea los valores utilizando separadores de miles
        para facilitar la lectura de los montos en pesos.
        """

        return "$" + f"{valor:,.0f}".replace(",", ".")

    # ======================================================
    # CONSULTA DE COTIZACIONES
    # ======================================================

    def cargar_cotizaciones(self):

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:
            filas = api.obtener_cotizaciones()

            seleccion_anterior = self.cotizacion_id

            self.tabla.delete(*self.tabla.get_children())

            self.cotizaciones = {}

            for fila in filas:

                identificador = str(fila[0])

                self.cotizaciones[identificador] = fila

                self.tabla.insert(
                    "",
                    "end",
                    iid=identificador,
                    values=(
                        f"COT-{fila[0]:06d}",
                        fila[1],
                        fila[2],
                        fila[3],
                        fila[8]
                    )
                )

            # Conservamos la selección al actualizar la tabla.
            if (
                seleccion_anterior is not None
                and self.tabla.exists(str(seleccion_anterior))
            ):
                self.tabla.selection_set(
                    str(seleccion_anterior)
                )
                self.seleccionar_cotizacion()

            else:
                self.cotizacion_id = None
                self.estado = None

                self.tabla_detalle.delete(
                    *self.tabla_detalle.get_children()
                )

                self.resumen.config(
                    text="Seleccione una cotización."
                )

        except (api.ErrorAPI, ValueError) as error:
            messagebox.showerror("Cotizaciones", str(error))

    # Seleccionamos cotizacion.
    # Encapsula la operación de seleccionar cotizacion dentro de cotizaciones_view para separar esta responsabilidad del resto del flujo.
    def seleccionar_cotizacion(self, evento=None):

        seleccion = self.tabla.selection()

        # Comprobamos la condición requerida antes de continuar.
        if not seleccion:
            return

        identificador = seleccion[0]

        self.cotizacion_id = int(identificador)

        self.estado = self.cotizaciones[identificador][8]

        self.cargar_detalle()

    # ======================================================
    # CONSULTA DE PARTIDAS Y TOTALES
    # ======================================================

    def cargar_detalle(self):

        # Comprobamos la condición requerida antes de continuar.
        if self.cotizacion_id is None:
            return

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Obtenemos detalle cotizacion.
            filas = api.obtener_detalle_cotizacion(
                self.cotizacion_id
            )

            # Obtenemos totales cotizacion.
            totales = api.obtener_totales_cotizacion(
                self.cotizacion_id
            )

            self.tabla_detalle.delete(
                *self.tabla_detalle.get_children()
            )

            self.detalles = {}

            for fila in filas:

                identificador = str(fila[0])

                self.detalles[identificador] = fila

                self.tabla_detalle.insert(
                    "",
                    "end",
                    iid=identificador,
                    values=(
                        fila[2],
                        fila[3],
                        fila[4],
                        fila[5],
                        self.moneda(fila[6]),
                        self.moneda(fila[7])
                    )
                )

            # Los cálculos se reciben desde el servidor.
            # La interfaz solamente presenta los resultados.
            texto = (
                f"Costo directo: "
                f"{self.moneda(totales['costo_directo'])}\n"
                f"Gastos generales: "
                f"{self.moneda(totales['gastos_generales'])}\n"
                f"Utilidad: "
                f"{self.moneda(totales['utilidad'])}\n"
                f"Neto: "
                f"{self.moneda(totales['neto'])}\n"
                f"IVA: "
                f"{self.moneda(totales['iva'])}\n"
                f"TOTAL: "
                f"{self.moneda(totales['total'])}"
            )

            self.resumen.config(text=texto)

        except (api.ErrorAPI, ValueError) as error:
            messagebox.showerror("Detalle", str(error))

    # ======================================================
    # FORMULARIO DE COTIZACIONES
    # ======================================================

    def formulario_cotizacion(self, editar=False):
        """
        Permite registrar o modificar los antecedentes
        del cliente y las condiciones de la cotización.
        """

        # Comprobamos la condición requerida antes de continuar.
        if not self.es_admin:
            return

        # Comprobamos la condición requerida antes de continuar.
        if editar and not self.verificar_edicion():
            return

        identificador = self.cotizacion_id

        # Creamos la ventana secundaria (formulario).
        formulario = tk.Toplevel(self.ventana)

        formulario.title(
            "Editar cotización" if editar
            else "Nueva cotización"
        )

        formulario.geometry("720x650")
        formulario.configure(bg=COLOR_FONDO)
        formulario.transient(self.ventana)
        formulario.grab_set()

        # Encabezado corporativo del formulario.

        tk.Label(
            formulario,
            text="Antecedentes de la cotización",
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=FUENTE_TITULO,
            pady=12
        ).pack(fill="x")

        # Creamos el contenedor (contenido).
        contenido = tk.Frame(
            formulario,
            bg=COLOR_FONDO
        )

        contenido.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=10
        )

        # Valores iniciales de una cotización nueva.

        valores = {
            "cliente": "",
            "proyecto": "",
            "vigencia": 7,
            "gg": 12,
            "utilidad": 15,
            "rut": "",
            "direccion": "",
            "telefono": "",
            "correo": "",
            "consideraciones": ""
        }

        # Cuando se edita, recuperamos los antecedentes
        # almacenados previamente en el servidor.

        if editar:

            fila = self.cotizaciones[str(identificador)]

            valores.update({
                "cliente": fila[1],
                "proyecto": fila[2],
                "vigencia": fila[4],
                "gg": fila[5],
                "utilidad": fila[6],
                "rut": fila[9],
                "direccion": fila[10],
                "telefono": fila[11],
                "correo": fila[12],
                "consideraciones": fila[13]
            })

        entradas = {}

        # Función reutilizable para construir los campos
        # sin repetir el código de etiquetas y entradas.

        def crear_campo(contenedor, fila, etiqueta, clave):

            tk.Label(
                contenedor,
                text=etiqueta,
                bg=COLOR_BLANCO,
                fg=COLOR_TEXTO,
                font=FUENTE_NORMAL
            ).grid(
                row=fila,
                column=0,
                padx=12,
                pady=5,
                sticky="w"
            )

            # Creamos el campo de entrada (entrada).
            entrada = ttk.Entry(
                contenedor,
                width=45,
                font=FUENTE_ENTRADA
            )

            entrada.insert(
                0, str(valores[clave])
            )

            entrada.grid(
                row=fila,
                column=1,
                padx=12,
                pady=5,
                sticky="ew"
            )

            entradas[clave] = entrada

        # ==================================================
        # DATOS DEL CLIENTE
        # ==================================================

        cliente_frame = tk.LabelFrame(
            contenido,
            text="Datos del cliente",
            bg=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA
        )

        cliente_frame.pack(
            fill="x",
            pady=5
        )

        cliente_frame.columnconfigure(1, weight=1)

        crear_campo(
            cliente_frame, 0,
            "Nombre o razón social *", "cliente"
        )

        crear_campo(
            cliente_frame, 1,
            "RUT", "rut"
        )

        crear_campo(
            cliente_frame, 2,
            "Dirección", "direccion"
        )

        crear_campo(
            cliente_frame, 3,
            "Teléfono", "telefono"
        )

        crear_campo(
            cliente_frame, 4,
            "Correo electrónico", "correo"
        )

        # ==================================================
        # DATOS DEL PROYECTO
        # ==================================================

        proyecto_frame = tk.LabelFrame(
            contenido,
            text="Datos de la cotización",
            bg=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA
        )

        proyecto_frame.pack(
            fill="x",
            pady=5
        )

        proyecto_frame.columnconfigure(1, weight=1)

        crear_campo(
            proyecto_frame, 0,
            "Proyecto *", "proyecto"
        )

        crear_campo(
            proyecto_frame, 1,
            "Vigencia (días)", "vigencia"
        )

        crear_campo(
            proyecto_frame, 2,
            "Gastos generales (%)", "gg"
        )

        crear_campo(
            proyecto_frame, 3,
            "Utilidad (%)", "utilidad"
        )

        # ==================================================
        # CONSIDERACIONES COMERCIALES
        # ==================================================

        tk.Label(
            contenido,
            text="Consideraciones comerciales",
            font=FUENTE_NORMAL_NEGRITA,
            bg=COLOR_FONDO
        ).pack(anchor="w", pady=(8, 3))

        consideraciones = tk.Text(
            contenido,
            height=3,
            font=FUENTE_NORMAL,
            wrap="word"
        )

        consideraciones.pack(fill="x")

        consideraciones.insert(
            "1.0",
            valores["consideraciones"]
        )

        # ==================================================
        # GUARDAR INFORMACIÓN
        # ==================================================

        def guardar():

            # Mantenemos el mismo orden de argumentos
            # utilizado por las funciones del servidor.

            datos = [
                entradas["cliente"].get().strip(),
                entradas["proyecto"].get().strip(),
                entradas["vigencia"].get().strip(),
                entradas["gg"].get().strip(),
                entradas["utilidad"].get().strip(),
                entradas["rut"].get().strip(),
                entradas["direccion"].get().strip(),
                entradas["telefono"].get().strip(),
                entradas["correo"].get().strip(),
                consideraciones.get(
                    "1.0", "end-1c"
                ).strip()
            ]

            # Validación de campos obligatorios.

            if not datos[0] or not datos[1]:

                # Informamos al usuario del resultado de la operación.
                messagebox.showwarning(
                    "Cotizaciones",
                    "Debe ingresar el cliente y el proyecto.",
                    parent=formulario
                )

                return

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                if editar:

                    api.actualizar_cotizacion(
                        identificador,
                        *datos
                    )

                else:

                    self.cotizacion_id = (
                        api.agregar_cotizacion(*datos)
                    )

                formulario.destroy()

                self.cargar_cotizaciones()

                # Informamos al usuario del resultado de la operación.
                messagebox.showinfo(
                    "Cotizaciones",
                    "Cotización guardada correctamente."
                )

            except (api.ErrorAPI, ValueError) as error:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Error",
                    str(error),
                    parent=formulario
                )

        # ==================================================
        # BOTONES INFERIORES
        # ==================================================

        botones = tk.Frame(
            contenido,
            bg=COLOR_FONDO
        )

        botones.pack(
            fill="x",
            pady=12
        )

        tk.Button(
            botones,
            text="Guardar cotización",
            command=guardar,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA,
            relief="flat",
            padx=15,
            pady=8
        ).pack(side="right")

        tk.Button(
            botones,
            text="Cancelar",
            command=formulario.destroy,
            font=FUENTE_NORMAL,
            padx=15,
            pady=7
        ).pack(side="right", padx=8)

    # Encapsula la operación de nueva cotizacion dentro de cotizaciones_view para separar esta responsabilidad del resto del flujo.
    def nueva_cotizacion(self):
        self.formulario_cotizacion()

    # Editamos cotizacion.
    # Encapsula la operación de editar cotizacion dentro de cotizaciones_view para separar esta responsabilidad del resto del flujo.
    def editar_cotizacion(self):
        self.formulario_cotizacion(editar=True)

    # ======================================================
    # CONTROL DE PERMISOS Y ESTADO
    # ======================================================

    def verificar_edicion(self):

        # Comprobamos la condición requerida antes de continuar.
        if not self.es_admin:
            return False

        # Comprobamos la condición requerida antes de continuar.
        if self.cotizacion_id is None:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Cotizaciones",
                "Seleccione una cotización."
            )

            return False

        if self.estado != "En elaboración":

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Cotizaciones",
                "Solo puede editar cotizaciones en elaboración."
            )

            return False

        return True

    # ======================================================
    # AGREGAR PARTIDAS
    # ======================================================

    def agregar_partida(self):

        # Comprobamos la condición requerida antes de continuar.
        if not self.verificar_edicion():
            return

        identificador = self.cotizacion_id

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Obtenemos partidas presupuestables.
            partidas = api.obtener_partidas_presupuestables()

            # Obtenemos detalle cotizacion.
            existentes = api.obtener_detalle_cotizacion(
                identificador
            )

            ids_existentes = {
                fila[1] for fila in existentes
            }

            partidas = [
                fila for fila in partidas
                if fila[0] not in ids_existentes
            ]

        except (api.ErrorAPI, ValueError) as error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror("Partidas", str(error))
            return

        # Comprobamos la condición requerida antes de continuar.
        if not partidas:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Partidas",
                "No hay partidas con APU disponibles."
            )

            return

        # Creamos la ventana secundaria (formulario).
        formulario = tk.Toplevel(self.ventana)

        formulario.title("Agregar partida")
        formulario.geometry("580x230")
        formulario.transient(self.ventana)
        formulario.grab_set()

        tk.Label(
            formulario,
            text="Seleccione una partida:"
        ).pack(pady=10)

        opciones = [
            f"{fila[1]} - {fila[2]}"
            for fila in partidas
        ]

        # Creamos el selector (selector).
        selector = ttk.Combobox(
            formulario,
            values=opciones,
            state="readonly",
            width=65
        )

        selector.pack(pady=5)
        selector.current(0)

        tk.Label(
            formulario,
            text="Cantidad:"
        ).pack(pady=5)

        # Creamos el campo de entrada (cantidad).
        cantidad = ttk.Entry(formulario)
        cantidad.insert(0, "1")
        cantidad.pack()

        # Procesamos los datos y ejecutamos el guardado correspondiente.
        def guardar():

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                partida = partidas[selector.current()]

                api.agregar_partida_cotizacion(
                    identificador,
                    partida[0],
                    cantidad.get()
                )

                formulario.destroy()

                self.cargar_detalle()

            except (api.ErrorAPI, ValueError) as error:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Partidas",
                    str(error),
                    parent=formulario
                )

        tk.Button(
            formulario,
            text="Agregar",
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            command=guardar
        ).pack(pady=15)

    # ======================================================
    # EDITAR CANTIDAD
    # ======================================================

    def editar_cantidad(self):

        # Comprobamos la condición requerida antes de continuar.
        if not self.verificar_edicion():
            return

        seleccion = self.tabla_detalle.selection()

        # Comprobamos la condición requerida antes de continuar.
        if not seleccion:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Partidas",
                "Seleccione una partida."
            )

            return

        detalle_id = int(seleccion[0])

        cantidad = simpledialog.askfloat(
            "Editar cantidad",
            "Ingrese la nueva cantidad:",
            initialvalue=self.detalles[seleccion[0]][5],
            minvalue=0.000001,
            parent=self.ventana
        )

        # Comprobamos la condición requerida antes de continuar.
        if cantidad is None:
            return

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            api.actualizar_partida_cotizacion(
                self.cotizacion_id,
                detalle_id,
                cantidad
            )

            self.cargar_detalle()

        except (api.ErrorAPI, ValueError) as error:
            messagebox.showerror("Partidas", str(error))

    # ======================================================
    # QUITAR PARTIDA
    # ======================================================

    def quitar_partida(self):

        # Comprobamos la condición requerida antes de continuar.
        if not self.verificar_edicion():
            return

        seleccion = self.tabla_detalle.selection()

        # Comprobamos la condición requerida antes de continuar.
        if not seleccion:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Partidas",
                "Seleccione una partida."
            )

            return

        confirmar = messagebox.askyesno(
            "Confirmar",
            "¿Desea quitar esta partida de la cotización?"
        )

        # Comprobamos la condición requerida antes de continuar.
        if not confirmar:
            return

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            api.eliminar_partida_cotizacion(
                self.cotizacion_id,
                int(seleccion[0])
            )

            self.cargar_detalle()

        except (api.ErrorAPI, ValueError) as error:
            messagebox.showerror("Partidas", str(error))

    # ======================================================
    # CAMBIAR ESTADO
    # ======================================================

    def cambiar_estado(self, estado):
        """
        Permite emitir, aprobar o cancelar una cotización.

        La aprobación requiere seleccionar una obra para
        realizar el traspaso al presupuesto de ejecución.
        """

        # Comprobamos la condición requerida antes de continuar.
        if not self.es_admin:
            return

        # Comprobamos la condición requerida antes de continuar.
        if self.cotizacion_id is None:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Cotizaciones",
                "Seleccione una cotización."
            )

            return

        # La aprobación utiliza un formulario especial
        # para seleccionar la obra correspondiente.

        if estado == "Aprobado":

            self.aprobar_cotizacion()

            return

        # Emitir y cancelar solamente requieren
        # confirmar el cambio de estado.

        confirmar = messagebox.askyesno(
            "Confirmar estado",
            f"¿Desea cambiar el estado a {estado}?"
        )

        # Comprobamos la condición requerida antes de continuar.
        if not confirmar:
            return

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            api.cambiar_estado_cotizacion(
                self.cotizacion_id,
                estado
            )

            self.cargar_cotizaciones()

            # Informamos al usuario del resultado de la operación.
            messagebox.showinfo(
                "Cotizaciones",
                "Estado actualizado correctamente."
            )

        except (api.ErrorAPI, ValueError) as error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Cotizaciones",
                str(error)
            )

    # ======================================================
    # APROBACIÓN Y VINCULACIÓN CON UNA OBRA
    # ======================================================

    def aprobar_cotizacion(self):
        """
        Abre un formulario para seleccionar la obra
        que recibirá el presupuesto de la cotización.
        """

        # Comprobamos la condición requerida antes de continuar.
        if not self.es_admin:
            return

        if self.estado != "Emitido":

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Cotizaciones",
                "Solo se pueden aprobar cotizaciones emitidas."
            )

            return

        identificador = self.cotizacion_id

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Consultamos las obras y los montos
            # registrados en el servidor.

            obras = api.obtener_obras()

            # Obtenemos totales cotizacion.
            totales = api.obtener_totales_cotizacion(
                identificador
            )

        except (api.ErrorAPI, ValueError) as error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Cotizaciones",
                str(error)
            )

            return

        # Si no existen obras, el administrador deberá
        # registrar una antes de continuar.

        if not obras:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Cotizaciones",
                "Debe registrar una obra antes de "
                "aprobar la cotización."
            )

            return

        # Creamos la ventana secundaria (formulario).
        formulario = tk.Toplevel(self.ventana)

        formulario.title("Aprobar cotización")
        formulario.geometry("600x370")
        formulario.configure(bg=COLOR_FONDO)
        formulario.transient(self.ventana)
        formulario.grab_set()

        # Encabezado del formulario.

        tk.Label(
            formulario,
            text="Aprobar cotización",
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            font=FUENTE_TITULO,
            pady=12
        ).pack(fill="x")

        # Creamos el contenedor (contenido).
        contenido = tk.Frame(
            formulario,
            bg=COLOR_FONDO
        )

        contenido.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=15
        )

        tk.Label(
            contenido,
            text=f"Cotización N.º {identificador:04d}",
            font=FUENTE_NORMAL_NEGRITA,
            bg=COLOR_FONDO
        ).pack(anchor="w")

        tk.Label(
            contenido,
            text="Seleccione la obra que recibirá el presupuesto:",
            font=FUENTE_NORMAL,
            bg=COLOR_FONDO
        ).pack(
            anchor="w",
            pady=(15, 5)
        )

        # El selector muestra las obras existentes.
        # Utilizamos sus identificadores para evitar
        # confusiones entre obras con nombres similares.

        selector = ttk.Combobox(
            contenido,
            values=[
                f"{obra[0]} - {obra[1]}"
                for obra in obras
            ],
            state="readonly",
            font=FUENTE_ENTRADA
        )

        selector.pack(fill="x")

        # Mostramos el costo directo que será traspasado.

        tk.Label(
            contenido,
            text=(
                "Presupuesto de ejecución: "
                f"{self.moneda(totales['costo_directo'])}"
            ),
            font=FUENTE_NORMAL_NEGRITA,
            fg=COLOR_PRINCIPAL,
            bg=COLOR_FONDO
        ).pack(
            anchor="w",
            pady=(20, 5)
        )

        tk.Label(
            contenido,
            text=(
                "Se traspasarán las partidas y sus precios "
                "históricos.\n"
                "La cotización aprobada no podrá modificarse."
            ),
            font=FUENTE_NORMAL,
            bg=COLOR_FONDO,
            justify="left"
        ).pack(anchor="w")

        # ==================================================
        # CONFIRMACIÓN DE LA APROBACIÓN
        # ==================================================

        def confirmar():

            posicion = selector.current()

            if posicion < 0:

                # Informamos al usuario del resultado de la operación.
                messagebox.showwarning(
                    "Cotizaciones",
                    "Debe seleccionar una obra.",
                    parent=formulario
                )

                return

            obra = obras[posicion]

            aceptar = messagebox.askyesno(
                "Confirmar aprobación",
                f"¿Desea aprobar la cotización y "
                f"traspasarla a la obra {obra[1]}?",
                parent=formulario
            )

            # Comprobamos la condición requerida antes de continuar.
            if not aceptar:
                return

            # Controlamos las excepciones que puedan producirse durante la operación.
            try:

                # El servidor realiza la aprobación
                # y el traspaso dentro de una transacción.

                api.cambiar_estado_cotizacion(
                    identificador,
                    "Aprobado",
                    obra[0]
                )

            except (api.ErrorAPI, ValueError) as error:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Cotizaciones",
                    str(error),
                    parent=formulario
                )

                return

            formulario.destroy()

            self.cargar_cotizaciones()

            # Informamos al usuario del resultado de la operación.
            messagebox.showinfo(
                "Cotizaciones",
                "Cotización aprobada correctamente.\n"
                "Las partidas fueron traspasadas "
                "al presupuesto de la obra."
            )

        # Creamos el contenedor (botones).
        botones = tk.Frame(
            contenido,
            bg=COLOR_FONDO
        )

        botones.pack(
            fill="x",
            pady=20
        )

        tk.Button(
            botones,
            text="Aprobar y traspasar",
            command=confirmar,
            bg="#2E7D32",
            fg=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA,
            relief="flat",
            padx=15,
            pady=8
        ).pack(side="right")

        tk.Button(
            botones,
            text="Cancelar",
            command=formulario.destroy,
            padx=15,
            pady=8
        ).pack(side="right", padx=8)

    # ======================================================
    # EXPORTACIÓN DE COTIZACIONES A PDF
    # ======================================================

    def exportar_pdf(self):
        """
        Consulta la cotización seleccionada mediante la API
        y permite guardar un documento PDF en el computador.
        """

        # Comprobamos la condición requerida antes de continuar.
        if self.cotizacion_id is None:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Exportar PDF",
                "Seleccione una cotización."
            )

            return

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            identificador = self.cotizacion_id

            # Consultamos los datos actualizados del servidor.
            cotizaciones = api.obtener_cotizaciones()

            cotizacion = next(
                (
                    fila for fila in cotizaciones
                    if fila[0] == identificador
                ),
                None
            )

            # Comprobamos la condición requerida antes de continuar.
            if cotizacion is None:

                # Informamos al usuario del resultado de la operación.
                messagebox.showerror(
                    "Exportar PDF",
                    "No se encontró la cotización."
                )

                return

            # Obtenemos detalle cotizacion.
            detalles = api.obtener_detalle_cotizacion(
                identificador
            )

            # Obtenemos totales cotizacion.
            totales = api.obtener_totales_cotizacion(
                identificador
            )

            # Comprobamos la condición requerida antes de continuar.
            if not detalles:

                # Informamos al usuario del resultado de la operación.
                messagebox.showwarning(
                    "Exportar PDF",
                    "La cotización no contiene partidas."
                )

                return

            # Abrimos el explorador de archivos para que
            # el usuario seleccione dónde guardar el PDF.
            ruta = filedialog.asksaveasfilename(
                parent=self.ventana,
                title="Guardar cotización",
                defaultextension=".pdf",
                filetypes=[
                    ("Documento PDF", "*.pdf")
                ],
                initialfile=(
                    f"Cotizacion_SEFEL_{identificador:04d}.pdf"
                )
            )

            # Si el usuario cancela, no generamos archivos.
            if not ruta:
                return

            generar_pdf_cotizacion(
                ruta,
                cotizacion,
                detalles,
                totales
            )

            # Informamos al usuario del resultado de la operación.
            messagebox.showinfo(
                "Exportar PDF",
                "Cotización exportada correctamente."
            )

        except Exception as error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Error de exportación",
                str(error)
            )

    # ======================================================
    # NAVEGACIÓN
    # ======================================================

    def volver(self):

        from .budget_view import BudgetView

        BudgetView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # Cerramos sesion.
    # Encapsula la operación de cerrar sesion dentro de cotizaciones_view para separar esta responsabilidad del resto del flujo.
    def cerrar_sesion(self):

        from .login import LoginView

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:
            api.logout()

        except api.ErrorAPI:
            pass

        for widget in self.ventana.winfo_children():
            widget.destroy()

        LoginView(self.ventana)
