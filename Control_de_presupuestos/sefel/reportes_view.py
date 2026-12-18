import logging
from pathlib import Path
import tkinter as tk

from tkinter import ttk, messagebox, filedialog

from . import cliente_api as api
from .styles import *

from .reportes import (
    reporte_recursos,
    reporte_apu,
    reporte_partidas,
    reporte_presupuesto_detallado,
    reporte_resumen_presupuestos
)


# Vista o componente ReportesView del sistema.
class ReportesView:

    # Inicializamos los atributos y la configuración de la instancia.
    def __init__(self, ventana, usuario, rol):

        self.ventana = ventana
        self.usuario = usuario
        self.rol = rol

        self.construir_interfaz()
        # Mantiene activa la sesión y el indicador de red también en Reportes.
        from .sincronizacion import iniciar
        iniciar(self, lambda: None)


    # ======================================================
    # CONSTRUCCIÓN DE LA INTERFAZ
    # ======================================================

    def construir_interfaz(self):

        # Limpiamos el contenido anterior de la ventana.

        for widget in self.ventana.winfo_children():
            widget.destroy()

        self.ventana.configure(bg=COLOR_FONDO)

        # Creamos el contenedor (cabecera).
        cabecera = tk.Frame(
            self.ventana,
            bg=COLOR_PRINCIPAL
        )

        cabecera.pack(fill="x")

        tk.Label(
            cabecera,
            text="SEFEL | Centro de reportes",
            font=FUENTE_TITULO,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO
        ).pack(
            side="left",
            padx=20,
            pady=15
        )

        tk.Button(
            cabecera,
            text="Volver a presupuestos",
            command=self.volver
        ).pack(
            side="right",
            padx=15
        )

        # Contenedor principal que divide la interfaz
        # entre el menú lateral y el área de reportes.

        cuerpo = tk.Frame(
            self.ventana,
            bg=COLOR_FONDO
        )

        cuerpo.pack(fill="both", expand=True)

        # Menú lateral de navegación.
        menu = tk.Frame(
            cuerpo,
            bg=COLOR_BLANCO,
            width=190
        )

        menu.pack(side="left", fill="y")
        menu.pack_propagate(False)

        opciones_menu = [
            ("Obras", self.ir_obras),
            ("Recursos", self.ir_recursos),
            ("Partidas", self.ir_partidas),
            ("APU", self.ir_apu),
            ("Presupuestos", self.volver),
            ("Gastos", self.ir_gastos),
            ("Comparar costos", self.ir_comparacion),
            ("Reportes", None)
        ]

        for texto, comando in opciones_menu:

            seleccionado = texto == "Reportes"

            tk.Button(
                menu,
                text=texto,
                command=comando,
                bg=COLOR_SELECCION if seleccionado else COLOR_BLANCO,
                fg=COLOR_PRINCIPAL if seleccionado else COLOR_TEXTO,
                activebackground=COLOR_SELECCION,
                font=FUENTE_NORMAL,
                relief="flat",
                anchor="w",
                cursor="hand2",
                padx=15,
                pady=10
            ).pack(fill="x", padx=5, pady=2)

        # Área derecha donde se muestran los cinco reportes.
        contenido = tk.Frame(
            cuerpo,
            bg=COLOR_FONDO
        )

        contenido.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=20
        )

        tk.Label(
            contenido,
            text="Reportes disponibles",
            font=FUENTE_TITULO,
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO
        ).pack(anchor="w")

        tk.Label(
            contenido,
            text="Seleccione el documento que desea generar.",
            font=FUENTE_NORMAL,
            bg=COLOR_FONDO,
            fg=COLOR_TEXTO_SECUNDARIO
        ).pack(
            anchor="w",
            pady=(5, 20)
        )

        formatos=tk.Frame(contenido,bg=COLOR_FONDO)
        formatos.pack(fill="x",pady=(0,10))
        tk.Label(formatos,text="Formato de exportación:",bg=COLOR_FONDO).pack(side="left")
        self.formato=ttk.Combobox(formatos,values=("PDF","Excel"),state="readonly",width=12)
        self.formato.pack(side="left",padx=8)
        self.formato.current(0)
        # Cada reporte tiene un título, una descripción
        # y una función asociada para generar su PDF.

        opciones = [
            (
                "Listado de recursos",
                "Consulta de recursos, categorías, precios y estados.",
                self.exportar_recursos
            ),
            (
                "Detalle de APU",
                "Recursos, consumos, costos parciales y subtotales.",
                self.exportar_apu
            ),
            (
                "Listado de partidas",
                "Partidas registradas, APU y costos directos.",
                self.exportar_partidas
            ),
            (
                "Presupuesto detallado",
                "Antecedentes, partidas, cantidades y total.",
                self.exportar_presupuesto
            ),
            (
                "Resumen de presupuestos",
                "Listado general de cotizaciones y sus estados.",
                self.exportar_resumen
            )
        ]

        for titulo, descripcion, comando in opciones:

            # Creamos el contenedor (tarjeta).
            tarjeta = tk.Frame(
                contenido,
                bg=COLOR_BLANCO,
                highlightbackground=COLOR_LINEA,
                highlightthickness=1
            )

            tarjeta.pack(
                fill="x",
                pady=5
            )

            # Creamos el contenedor (informacion).
            informacion = tk.Frame(
                tarjeta,
                bg=COLOR_BLANCO
            )

            informacion.pack(
                side="left",
                fill="both",
                expand=True,
                padx=15,
                pady=12
            )

            tk.Label(
                informacion,
                text=titulo,
                font=FUENTE_NORMAL_NEGRITA,
                bg=COLOR_BLANCO,
                fg=COLOR_TEXTO
            ).pack(anchor="w")

            tk.Label(
                informacion,
                text=descripcion,
                font=FUENTE_NORMAL,
                bg=COLOR_BLANCO,
                fg=COLOR_TEXTO_SECUNDARIO
            ).pack(
                anchor="w",
                pady=(5, 0)
            )

            tk.Button(
                tarjeta,
                text="Generar reporte",
                command=comando,
                bg=COLOR_PRINCIPAL,
                fg=COLOR_BLANCO,
                activebackground=COLOR_PRINCIPAL_ACTIVO,
                activeforeground=COLOR_BLANCO,
                font=FUENTE_NORMAL_NEGRITA,
                relief="flat",
                cursor="hand2",
                padx=15,
                pady=7
            ).pack(
                side="right",
                padx=15
            )

        # Barra inferior para mantener disponible
        # el cierre de sesión desde este módulo.

        pie = tk.Frame(
            self.ventana,
            bg=COLOR_FONDO
        )

        pie.pack(
            fill="x",
            padx=20,
            pady=10
        )

        tk.Label(
            pie,
            text=f"Usuario: {self.usuario}",
            bg=COLOR_FONDO,
            font=FUENTE_NORMAL
        ).pack(side="left")

        tk.Button(
            pie,
            text="Cerrar sesión",
            command=self.cerrar_sesion
        ).pack(side="right")


    # ======================================================
    # PROCEDIMIENTO GENERAL DE EXPORTACIÓN
    # ======================================================

    def guardar_reporte(self, nombre, funcion, *argumentos):
        """Selecciona formato y destino sin perder los datos al cancelar o fallar."""
        try:
            excel = getattr(self, "formato", None) is not None and self.formato.get() == "Excel"
            extension = ".xlsx" if excel else ".pdf"
            if excel:
                from . import reportes_excel
                funcion = getattr(reportes_excel, funcion.__name__)
            nombre = str(Path(nombre).with_suffix(extension))
            ruta = filedialog.asksaveasfilename(
                parent=self.ventana,
                title="Guardar reporte",
                defaultextension=extension,
                filetypes=[("Libro Excel", "*.xlsx") if excel else ("Documento PDF", "*.pdf")],
                initialfile=nombre
            )
            if not ruta:
                return
            if Path(ruta).suffix.lower() != extension:
                messagebox.showwarning("Formato del reporte",
                    f"El nombre debe terminar en {extension}. Seleccione nuevamente el destino.",
                    parent=self.ventana)
                return
            funcion(ruta, *argumentos)
        except ModuleNotFoundError:
            messagebox.showerror("Dependencia de reportes",
                "Falta una dependencia. Cierre SEFEL y ejecute Instalar.bat antes de exportar.",
                parent=self.ventana)
            return
        except PermissionError:
            messagebox.showerror("No se pudo guardar",
                "Cierre el archivo si está abierto y compruebe los permisos de la carpeta.",
                parent=self.ventana)
            return
        except OSError:
            messagebox.showerror("No se pudo guardar",
                "Compruebe el espacio disponible y elija una carpeta accesible.",
                parent=self.ventana)
            return
        except (api.ErrorAPI, ValueError) as error:
            messagebox.showerror("Error al generar reporte", str(error), parent=self.ventana)
            return
        except Exception as error:
            logging.getLogger("sefel.cliente").error("Exportación (%s)", type(error).__name__)
            messagebox.showerror("Error al generar reporte",
                "No se pudo completar la exportación. Intente con otro formato o revise el registro de aplicación.",
                parent=self.ventana)
            return
        messagebox.showinfo("Reportes", "Reporte generado correctamente.", parent=self.ventana)


    # ======================================================
    # SELECTOR DE REGISTROS
    # ======================================================

    def seleccionar_registro(
        self,
        titulo,
        registros,
        etiquetas,
        comando
    ):
        """
        Crea una ventana para seleccionar una partida
        o una cotización antes de generar su reporte.
        """

        # Comprobamos la condición requerida antes de continuar.
        if not registros:

            # Informamos al usuario del resultado de la operación.
            messagebox.showwarning(
                "Reportes",
                "No existen registros disponibles."
            )

            return

        # Creamos la ventana secundaria (formulario).
        formulario = tk.Toplevel(self.ventana)

        formulario.title(titulo)
        formulario.geometry("650x180")
        formulario.transient(self.ventana)
        formulario.grab_set()

        tk.Label(
            formulario,
            text=titulo,
            font=FUENTE_SUBTITULO
        ).pack(pady=15)

        # Creamos el selector (selector).
        selector = ttk.Combobox(
            formulario,
            values=etiquetas,
            state="readonly",
            width=75
        )

        selector.pack(padx=15)
        selector.current(0)

        # Procesamos la confirmación del usuario.
        def confirmar():

            registro = registros[selector.current()]

            formulario.destroy()

            comando(registro)

        tk.Button(
            formulario,
            text="Generar reporte",
            command=confirmar,
            bg=COLOR_PRINCIPAL,
            fg=COLOR_BLANCO
        ).pack(pady=20)


    # ======================================================
    # REPORTE DE RECURSOS
    # ======================================================

    def exportar_recursos(self):

        self.guardar_reporte(
            "SEFEL_Listado_Recursos.pdf",
            reporte_recursos
        )


    # ======================================================
    # REPORTE DE APU
    # ======================================================

    def exportar_apu(self):

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Obtenemos partidas.
            partidas = api.obtener_partidas()

            etiquetas = [
                f"{fila[1]} - {fila[2]}"
                for fila in partidas
            ]

            # Ejecutamos la generación solicitada.
            def generar(partida):

                self.guardar_reporte(
                    "SEFEL_Detalle_APU.pdf",
                    reporte_apu,
                    partida[0],
                    partida[2]
                )

            self.seleccionar_registro(
                "Seleccione una partida",
                partidas,
                etiquetas,
                generar
            )

        except Exception as error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Reportes",
                str(error)
            )


    # ======================================================
    # REPORTE DE PARTIDAS
    # ======================================================

    def exportar_partidas(self):

        self.guardar_reporte(
            "SEFEL_Listado_Partidas.pdf",
            reporte_partidas
        )


    # ======================================================
    # REPORTE DE PRESUPUESTO DETALLADO
    # ======================================================

    def exportar_presupuesto(self):

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            # Obtenemos cotizaciones.
            cotizaciones = api.obtener_cotizaciones()

            etiquetas = [
                f"N.º {fila[0]} - {fila[2]} - {fila[8]}"
                for fila in cotizaciones
            ]

            # Ejecutamos la generación solicitada.
            def generar(cotizacion):

                self.guardar_reporte(
                    f"SEFEL_Presupuesto_{cotizacion[0]}.pdf",
                    reporte_presupuesto_detallado,
                    cotizacion[0]
                )

            self.seleccionar_registro(
                "Seleccione una cotización",
                cotizaciones,
                etiquetas,
                generar
            )

        except Exception as error:

            # Informamos al usuario del resultado de la operación.
            messagebox.showerror(
                "Reportes",
                str(error)
            )


    # ======================================================
    # REPORTE RESUMEN DE PRESUPUESTOS
    # ======================================================

    def exportar_resumen(self):

        self.guardar_reporte(
            "SEFEL_Resumen_Presupuestos.pdf",
            reporte_resumen_presupuestos
        )

    # ======================================================
    # NAVEGACIÓN ENTRE LOS MÓDULOS DEL SISTEMA
    # ======================================================

    def ir_obras(self):

        from .main_view import MainView

        MainView(self.ventana, self.usuario, self.rol)

    # Abrimos la vista de recursos.
    def ir_recursos(self):

        from .resources_view import ResourcesView

        ResourcesView(self.ventana, self.usuario, self.rol)

    # Abrimos la vista de partidas.
    def ir_partidas(self):

        from .partidas_view import PartidasView

        PartidasView(self.ventana, self.usuario, self.rol)

    # Abrimos la vista de APU.
    def ir_apu(self):

        from .apu_view import APUView

        APUView(self.ventana, self.usuario, self.rol)

    # Abrimos la vista de gastos.
    def ir_gastos(self):

        from .expenses_view import ExpensesView

        ExpensesView(self.ventana, self.usuario, self.rol)

    # Abrimos la vista de comparacion.
    def ir_comparacion(self):

        from .compare_view import CompareView

        CompareView(self.ventana, self.usuario, self.rol)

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
