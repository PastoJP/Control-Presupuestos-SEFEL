import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from .presentacion import moneda_cl, numero_entrada, error_consulta, restaurar_seleccion
from .validaciones import ErrorValidacion, fecha_gasto, texto, clave_texto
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

from .cliente_api import (
    obtener_obras,
    agregar_gasto,
    obtener_gastos,
    actualizar_gasto, obtener_partidas_obra
)


# Vista o componente ExpensesView del sistema.
class ExpensesView:

    # Inicializamos los atributos y la configuración de la instancia.
    def __init__(self, ventana, usuario, rol="administrador"):
        self.ventana = ventana
        self.usuario = usuario
        self.rol = rol
        self.obras = []
        self._partidas_obra = {}
        self._revision_edicion = None

        # Guarda el ID del gasto que se está editando.
        self.gasto_editando_id = None

        # Relaciona cada fila de la tabla con el ID real del gasto.
        self.ids_gastos = {}
        self.datos_gastos = {}

        from .transicion import preparar_pantalla
        with preparar_pantalla(self):
            self.crear_interfaz()
        from .sincronizacion import iniciar
        iniciar(self, self.actualizar_catalogos)

    def limpiar(self):
        for widget in self.ventana.winfo_children():
            widget.destroy()

    # Creamos interfaz.
    def crear_interfaz(self):
        self.crear_barra_superior()

        # Creamos el contenedor (cuerpo).
        cuerpo = tk.Frame(
            self.contenedor,
            bg=COLOR_FONDO
        )

        cuerpo.pack(
            fill="both",
            expand=True
        )

        self.crear_menu(cuerpo)
        self.crear_contenido(cuerpo)

    # Creamos barra superior.
    def crear_barra_superior(self):
        barra = tk.Frame(
            self.contenedor,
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
    def crear_menu(self, cuerpo):
        """Construye la navegación común y resalta Gastos."""
        from .navegacion import crear_menu_lateral
        crear_menu_lateral(cuerpo, self, "Gastos")

    # Creamos contenido.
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
            text="GASTOS",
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

        # Comprobamos el rol antes de continuar con la operación.
        if self.rol != "gerencia":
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

    # FORMULARIO

    def crear_formulario(self, contenido):
        self.panel_formulario = tk.Frame(
            contenido,
            bg=COLOR_BLANCO,
            bd=1,
            relief="solid",
            padx=20,
            pady=20
        )

        self.panel_formulario.pack(
            fill="x",
            pady=(0, 20)
        )

        # Creamos la etiqueta (titulo formulario).
        self.titulo_formulario = tk.Label(
            self.panel_formulario,
            text="Registrar gasto real",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=("Arial", 14, "bold")
        )

        self.titulo_formulario.grid(
            row=0,
            column=0,
            columnspan=3,
            sticky="w",
            pady=(0, 15)
        )

        # OBRA

        tk.Label(
            self.panel_formulario,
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

        # Creamos el selector (combo obra).
        self.combo_obra = ttk.Combobox(
            self.panel_formulario,
            state="readonly",
            font=FUENTE_NORMAL
        )

        self.combo_obra.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=5,
            pady=(5, 10)
        )

        # PARTIDA

        tk.Label(
            self.panel_formulario,
            text="Partida * (seleccionar o escribir)",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).grid(
            row=1,
            column=1,
            sticky="w",
            padx=5
        )

        # Creamos el campo de entrada (entrada partida).
        self.entrada_partida = ttk.Combobox(
            self.panel_formulario, state="normal",
            font=FUENTE_ENTRADA
        )
        self.combo_obra.bind("<<ComboboxSelected>>",self.cambiar_obra)

        self.entrada_partida.grid(
            row=2,
            column=1,
            sticky="ew",
            padx=5,
            pady=(5, 10)
        )

        # CONCEPTO

        tk.Label(
            self.panel_formulario,
            text="Concepto *",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).grid(
            row=1,
            column=2,
            sticky="w",
            padx=5
        )

        # Creamos el campo de entrada (entrada concepto).
        self.entrada_concepto = tk.Entry(
            self.panel_formulario,
            font=FUENTE_ENTRADA
        )

        self.entrada_concepto.grid(
            row=2,
            column=2,
            sticky="ew",
            padx=5,
            pady=(5, 10)
        )

        # MONTO

        tk.Label(
            self.panel_formulario,
            text="Monto * ($ CLP, ej. 1.500,25)",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).grid(
            row=3,
            column=0,
            sticky="w",
            padx=5
        )

        # Creamos el campo de entrada (entrada monto).
        self.entrada_monto = tk.Entry(
            self.panel_formulario,
            font=FUENTE_ENTRADA
        )

        from .interfaz_profesional import validar_en_campo
        validar_en_campo(self.entrada_monto,lambda v:numero_entrada(v,"Monto",positivo=True))
        from .validaciones import texto
        validar_en_campo(self.entrada_partida,lambda v:texto(v,"Partida"))
        validar_en_campo(self.entrada_concepto,lambda v:texto(v,"Concepto"))
        self.entrada_monto.grid(
            row=4,
            column=0,
            sticky="ew",
            padx=5,
            pady=(5, 10)
        )

        # FECHA

        tk.Label(
            self.panel_formulario,
            text="Fecha * (DD-MM-AAAA)",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA
        ).grid(
            row=3,
            column=1,
            sticky="w",
            padx=5
        )

        # Creamos el campo de entrada (entrada fecha).
        fila_fecha=tk.Frame(self.panel_formulario,bg=COLOR_BLANCO)
        fila_fecha.grid(row=4,column=1,sticky="ew",padx=5,pady=(5,10))
        self.entrada_fecha = tk.Entry(
            fila_fecha,
            font=FUENTE_ENTRADA
        )

        validar_en_campo(self.entrada_fecha,fecha_gasto)
        self.entrada_fecha.pack(side="left",fill="x",expand=True)
        ttk.Button(fila_fecha,text="Fecha…",command=self.elegir_fecha).pack(side="right",padx=(4,0))

        self.entrada_fecha.insert(
            0,
            datetime.now().strftime("%d-%m-%Y")
        )

        # BOTONES

        self.frame_botones = tk.Frame(
            self.panel_formulario,
            bg=COLOR_BLANCO
        )

        self.frame_botones.grid(
            row=4,
            column=2,
            sticky="e",
            padx=5
        )

        # Creamos el botón (boton guardar).
        self.boton_guardar = tk.Button(
            self.frame_botones,
            text="Guardar gasto",
            command=self.guardar_gasto,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            activebackground=COLOR_PRINCIPAL,
            activeforeground=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA,
            cursor="hand2"
        )

        self.boton_guardar.pack(
            side="left",
            padx=(0, 5),
            ipadx=8,
            ipady=3
        )

        # Creamos el botón (boton cancelar).
        self.boton_cancelar = tk.Button(
            self.frame_botones,
            text="Cancelar edición",
            command=self.cancelar_edicion,
            bg="#dddddd",
            fg=COLOR_TEXTO,
            font=FUENTE_NORMAL_NEGRITA,
            cursor="hand2"
        )

        # Este botón solo aparece mientras se edita.
        self.boton_cancelar.pack_forget()

        self.panel_formulario.columnconfigure(
            0,
            weight=1
        )

        self.panel_formulario.columnconfigure(
            1,
            weight=1
        )

        self.panel_formulario.columnconfigure(
            2,
            weight=1
        )

        self.cargar_obras()

    # TABLA

    def crear_tabla(self, contenido):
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

        # Creamos el contenedor (fila titulo).
        fila_titulo = tk.Frame(
            panel_tabla,
            bg=COLOR_BLANCO
        )

        fila_titulo.pack(
            fill="x",
            pady=(0, 10)
        )

        tk.Label(
            fila_titulo,
            text="Gastos registrados",
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO,
            font=("Arial", 14, "bold")
        ).pack(
            side="left"
        )

        # Creamos el botón (boton editar).
        boton_editar = tk.Button(
            fila_titulo,
            text="Editar gasto seleccionado",
            command=self.editar_gasto_seleccionado,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO,
            activebackground=COLOR_PRINCIPAL,
            activeforeground=COLOR_BLANCO,
            font=FUENTE_NORMAL_NEGRITA,
            cursor="hand2"
        )

        # Comprobamos el rol antes de continuar con la operación.
        if self.rol != "gerencia":
            boton_editar.pack(
                side="right",
                ipadx=8,
                ipady=3
            )

        columnas = (
            "obra",
            "partida",
            "concepto",
            "monto",
            "fecha"
        )

        # Creamos la tabla (tabla).
        self.tabla = ttk.Treeview(
            panel_tabla,
            columns=columnas,
            show="headings"
        )

        self.tabla.heading(
            "obra",
            text="Obra"
        )

        self.tabla.heading(
            "partida",
            text="Partida"
        )

        self.tabla.heading(
            "concepto",
            text="Concepto"
        )

        self.tabla.heading(
            "monto",
            text="Monto"
        )

        self.tabla.heading(
            "fecha",
            text="Fecha"
        )

        self.tabla.column(
            "obra",
            width=210
        )

        self.tabla.column(
            "partida",
            width=160
        )

        self.tabla.column(
            "concepto",
            width=220
        )

        self.tabla.column(
            "monto",
            width=120,
            anchor="e"
        )

        self.tabla.column(
            "fecha",
            width=110,
            anchor="center"
        )

        self.tabla.pack(
            fill="both",
            expand=True
        )

        # Comprobamos el rol antes de continuar con la operación.
        if self.rol != "gerencia":
            self.tabla.bind(
                "<Double-1>",
            self.editar_gasto_seleccionado
        )

        # Comprobamos el rol antes de continuar con la operación.
        if self.rol == "gerencia":
            texto_ayuda = "Modo consulta: puede revisar los gastos registrados."
        else:
            texto_ayuda = (
                "Seleccione un gasto y presione Editar gasto seleccionado "
                "o haga doble clic sobre él."
            )

        tk.Label(
            panel_tabla,
            text=texto_ayuda,
            bg=COLOR_BLANCO,
            fg=COLOR_TEXTO_SECUNDARIO,
            font=("Arial", 9)
        ).pack(
            anchor="w",
            pady=(10, 0)
        )
        self.cargar_gastos()

    # OBRAS

    def cargar_obras(self):
        # Conserva la selección usando el identificador, nunca el nombre.
        anterior = self.combo_obra.current()
        obra_id = self.obras[anterior][0] if 0 <= anterior < len(self.obras) else None
        try:
            obras = obtener_obras()
        except ErrorAPI as error:
            return error_consulta(self, "Obras", error)
        self.obras = obras
        self.combo_obra["values"] = [
            f"OBR-{obra[0]:06d} | {obra[1]}" for obra in obras
        ]
        indice = next((i for i, obra in enumerate(obras) if obra[0] == obra_id), -1)
        if indice >= 0:
            self.combo_obra.current(indice)
        else:
            self.combo_obra.set("")
        return True

    def actualizar_catalogos(self):
        # Gerencia no dispone del formulario de registro.
        if self.rol == "administrador" and not self.cargar_obras():
            return False
        return self.cargar_gastos()

    def elegir_fecha(self):
        from .interfaz_profesional import calendario_fecha
        valor=calendario_fecha(self.ventana,self.entrada_fecha.get())
        if valor:
            self.entrada_fecha.delete(0,tk.END);self.entrada_fecha.insert(0,valor)

    def cambiar_obra(self,event=None):
        self.cargar_partidas_obra(limpiar=True)

    def cargar_partidas_obra(self,limpiar=False):
        # No conservar partidas de la obra anterior si falla la conexión.
        self._partidas_obra={}
        self.entrada_partida.configure(values=())
        if limpiar:self.entrada_partida.set("")
        indice=self.combo_obra.current()
        if not 0<=indice<len(self.obras):
            self._partidas_obra={};self.entrada_partida.configure(values=());return
        try:filas=obtener_partidas_obra(self.obras[indice][0])
        except ErrorAPI as error:
            messagebox.showerror("Partidas",str(error),parent=self.ventana);return
        self._partidas_obra={(f"{codigo} | {nombre}" if codigo else nombre):(pid,nombre)
                             for pid,codigo,nombre in filas}
        self.entrada_partida.configure(values=list(self._partidas_obra))
        if limpiar:self.entrada_partida.set("")

    # VALIDACIONES

    def obtener_datos_formulario(self):
        indice = self.combo_obra.current()

        partida = self.entrada_partida.get().strip()
        concepto = self.entrada_concepto.get().strip()
        monto_texto = self.entrada_monto.get().strip()
        fecha = self.entrada_fecha.get().strip()

        # Validar obra
        if indice == -1:
            messagebox.showerror(
                "Datos incompletos",
                "Debe seleccionar una obra."
            )
            return None

        # Validar partida
        if partida == "":
            messagebox.showerror(
                "Datos incompletos",
                "Debe ingresar una partida."
            )
            return None

        # Validar concepto
        if concepto == "":
            messagebox.showerror(
                "Datos incompletos",
                "Debe ingresar un concepto."
            )
            return None

        # Validar monto vacío
        if monto_texto == "":
            messagebox.showerror(
                "Monto requerido",
                "Debe ingresar un monto."
            )
            return None

        # Valida antes de enviar; acepta el separador decimal chileno.
        try:
            monto = numero_entrada(monto_texto, "Monto", positivo=True)
        except ErrorValidacion as error:
            messagebox.showerror("Monto inválido", str(error))
            self.entrada_monto.focus_set()
            return None

        try:
            fecha=fecha_gasto(fecha)
            concepto=texto(concepto,"Concepto")
            opciones=getattr(self,"_partidas_obra",{})
            elegida=opciones.get(partida)
            if elegida is None:
                partida=texto(partida,"Partida")
                compatibles=[x for x in opciones.values() if clave_texto(x[1])==clave_texto(partida)]
                if len(compatibles)>1:
                    raise ErrorValidacion("Seleccione la partida por su código.")
                if compatibles:elegida=compatibles[0]
                elif not messagebox.askyesno("Gasto no presupuestado",
                    "La partida no está en el presupuesto de esta obra. ¿Registrar el gasto fuera de presupuesto?",parent=self.ventana):
                    return None
            pid,partida=elegida if elegida else (None,partida)
        except ErrorValidacion as error:
            messagebox.showerror("Datos inválidos",str(error),parent=self.ventana);return None
        return self.obras[indice][0],partida,concepto,monto,fecha,pid

    # GUARDAR NUEVO GASTO

    def guardar_gasto(self):
        if self.rol != "administrador":
            return
        # Si estamos editando, el mismo botón guarda cambios.
        if self.gasto_editando_id is not None:
            self.guardar_cambios()
            return

        # Obtenemos datos formulario.
        datos = self.obtener_datos_formulario()

        # Comprobamos la condición requerida antes de continuar.
        if datos is None:
            return

        obra_id = datos[0]
        partida = datos[1]
        concepto = datos[2]
        monto = datos[3]
        fecha = datos[4]

        try:
            agregar_gasto(*datos)
        except ErrorAPI as error:
            # El usuario conserva sus datos si falla el guardado.
            messagebox.showerror("No se pudo guardar el gasto", str(error))
            return

        # Informamos al usuario del resultado de la operación.
        messagebox.showinfo(
            "Gasto registrado",
            "El gasto se guardó correctamente."
        )

        self.limpiar_formulario()

        self.cargar_gastos()

    # EDITAR GASTO

    def editar_gasto_seleccionado(self, event=None):
        if self.rol != "administrador":
            return
        seleccion = self.tabla.selection()

        # Comprobamos la condición requerida antes de continuar.
        if not seleccion:
            messagebox.showerror(
                "Gasto no seleccionado",
                "Debe seleccionar un gasto para editar."
            )
            return

        fila = seleccion[0]

        gasto_id = self.ids_gastos.get(
            fila
        )

        # Comprobamos la condición requerida antes de continuar.
        if gasto_id is None:
            return

        # El importe de pantalla es solo visual. Se edita el valor original
        # y se elige la obra por ID incluso si dos obras tienen igual nombre.
        registro = self.datos_gastos.get(gasto_id)
        if registro is None:
            messagebox.showwarning("Gasto", "El registro ya no está disponible.")
            return
        _, _, partida, concepto, monto, fecha, obra_id = registro[:7]
        pid=registro[7] if len(registro)>7 else None
        self._revision_edicion=registro[8] if len(registro)>8 else None
        monto_texto = str(monto)
        indice_obra = next((i for i, obra in enumerate(self.obras)
                            if obra[0] == obra_id), -1)
        if indice_obra < 0:
            if not self.cargar_obras():
                return
            indice_obra = next((i for i, obra in enumerate(self.obras)
                                if obra[0] == obra_id), -1)
        if indice_obra < 0:
            messagebox.showerror("Gasto", "La obra asociada ya no está disponible.")
            return
        self.gasto_editando_id = gasto_id
        self.combo_obra.current(indice_obra)

        # El selector conserva el ID y no solo la descripción mostrada.
        if isinstance(self.entrada_partida,ttk.Combobox):
            self.cargar_partidas_obra()
            partida = next((e for e,(p,n) in self._partidas_obra.items() if p==pid and clave_texto(n)==clave_texto(partida)),partida)
        # Cargar partida.
        self.entrada_partida.delete(
            0,
            tk.END
        )

        self.entrada_partida.insert(
            0,
            partida
        )

        # Cargar concepto.
        self.entrada_concepto.delete(
            0,
            tk.END
        )

        self.entrada_concepto.insert(
            0,
            concepto
        )

        # Cargar monto.
        self.entrada_monto.delete(
            0,
            tk.END
        )

        self.entrada_monto.insert(
            0,
            monto_texto
        )

        # Cargar fecha.
        self.entrada_fecha.delete(
            0,
            tk.END
        )

        self.entrada_fecha.insert(
            0,
            fecha
        )

        self.titulo_formulario.config(
            text="Editar gasto"
        )

        self.boton_guardar.config(
            text="Guardar cambios"
        )

        self.boton_cancelar.pack(
            side="left",
            padx=(5, 0),
            ipadx=8,
            ipady=3
        )

        self.entrada_concepto.focus()

    # GUARDAR CAMBIOS

    def guardar_cambios(self):
        if self.rol != "administrador":
            return
        # Comprobamos la condición requerida antes de continuar.
        if self.gasto_editando_id is None:
            return

        # Obtenemos datos formulario.
        datos = self.obtener_datos_formulario()

        # Comprobamos la condición requerida antes de continuar.
        if datos is None:
            return

        obra_id = datos[0]
        partida = datos[1]
        concepto = datos[2]
        monto = datos[3]
        fecha = datos[4]

        try:
            registro=self.datos_gastos.get(self.gasto_editando_id)
            if registro and tuple(datos[:5])==(registro[6],registro[2],registro[3],registro[4],registro[5]) and (len(datos)==5 or len(registro)<8 or datos[5]==registro[7]):
                messagebox.showinfo("Gasto","No hay cambios para guardar.",parent=self.ventana);return
            resultado = actualizar_gasto(self.gasto_editando_id,*datos,
                                         revision_esperada=getattr(self,"_revision_edicion",None))
        except ErrorAPI as error:
            messagebox.showerror("No se pudo actualizar el gasto", str(error))
            return
        if not resultado:
            messagebox.showwarning("Gasto", "El registro ya no existe. No se guardaron cambios.")
            return

        # Informamos al usuario del resultado de la operación.
        messagebox.showinfo(
            "Gasto actualizado",
            "Los cambios del gasto se guardaron correctamente."
        )

        self.cancelar_edicion()

        self.cargar_gastos()

    # CANCELAR EDICIÓN

    def cancelar_edicion(self):
        self.gasto_editando_id = None

        self.titulo_formulario.config(
            text="Registrar gasto real"
        )

        self.boton_guardar.config(
            text="Guardar gasto"
        )

        self.boton_cancelar.pack_forget()

        self.limpiar_formulario()

        # Quitar selección visual de la tabla.
        for fila in self.tabla.selection():
            self.tabla.selection_remove(
                fila
            )

    # LIMPIAR FORMULARIO

    def limpiar_formulario(self):
        self.combo_obra.set("")
        self._partidas_obra={}
        if isinstance(self.entrada_partida,ttk.Combobox): self.entrada_partida.configure(values=())

        self.entrada_partida.delete(
            0,
            tk.END
        )

        self.entrada_concepto.delete(
            0,
            tk.END
        )

        self.entrada_monto.delete(
            0,
            tk.END
        )

        self.entrada_fecha.delete(
            0,
            tk.END
        )

        self.entrada_fecha.insert(
            0,
            datetime.now().strftime("%d-%m-%Y")
        )

    # CARGAR GASTOS

    def cargar_gastos(self):
        # Consultar primero; una caída de red no debe vaciar la última tabla.
        try:
            gastos = obtener_gastos()
        except ErrorAPI as error:
            return error_consulta(self, "Gastos", error)
        seleccion = self.tabla.selection()
        posicion=self.tabla.yview()[0]
        for registro in self.tabla.get_children():
            self.tabla.delete(registro)
        self.ids_gastos.clear()
        self.datos_gastos.clear()
        for gasto in gastos:
            gasto_id, nombre_obra, partida, concepto, monto, fecha, obra_id = gasto[:7]
            fila = self.tabla.insert("", "end", iid=str(gasto_id), values=(
                f"OBR-{obra_id:06d} | {nombre_obra}", partida, concepto,
                moneda_cl(monto), fecha))
            self.ids_gastos[fila] = gasto_id
            self.datos_gastos[gasto_id] = gasto
        restaurar_seleccion(self.tabla, seleccion)
        self.tabla.yview_moveto(posicion)
        return True

    def ir_recursos(self):
        """
        Permite acceder al maestro de recursos desde
        el módulo de Gastos.
        """

        # Importa la clase que construye la interfaz
        # gráfica del maestro de recursos.
        # Se importa dentro de la función para evitar
        # dependencias circulares entre los módulos.

        from .resources_view import ResourcesView

        # Reutiliza la ventana principal de la aplicación.
        # Conserva el usuario que inició sesión y su rol,
        # evitando que los permisos cambien al navegar.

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

        # Abrimos la pantalla utilizando la misma ventana
        # y conservando los datos de la sesión actual.
        # Esto permite mantener los permisos del usuario
        # durante la navegación entre módulos.

        PartidasView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # NAVEGACIÓN

    def ir_obras(self):
        from .main_view import MainView

        MainView(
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

    # Abrimos la vista de comparacion.
    def ir_comparacion(self):
        from .compare_view import CompareView

        CompareView(
            self.ventana,
            self.usuario,
            self.rol
        )

    # ==================================================
    # CIERRE DE SESIÓN
    # ==================================================

    def cerrar_sesion(self):

        # Importamos la pantalla de inicio de sesión
        # dentro de la función para evitar dependencias
        # circulares entre los diferentes módulos.

        from .login import LoginView

        # Elimina los componentes gráficos de Gastos
        # sin cerrar la aplicación ni eliminar
        # los registros almacenados en SQLite.

        self.limpiar()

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

