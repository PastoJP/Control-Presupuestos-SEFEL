"""Menú lateral común para todas las pantallas autenticadas de SEFEL.

El menú se construye con un único catálogo: agregar o quitar una sección
requiere modificar este archivo, no nueve listas distintas. No consulta ni
modifica bases de datos; únicamente organiza la navegación de la interfaz.
"""
from importlib import import_module
import tkinter as tk

from .styles import (
    COLOR_BLANCO, COLOR_LINEA, COLOR_PRINCIPAL, COLOR_SELECCION,
    COLOR_TEXTO, COLOR_TEXTO_SECUNDARIO, FUENTE_NORMAL, FUENTE_NORMAL_NEGRITA,
)

# Registro cerrado de destinos. Cada tupla identifica el texto del botón,
# el archivo Python del módulo y la clase que construye su pantalla.
# La misma lista se usa para Administración y Gerencia. La API y cada vista
# conservan sus reglas de permisos; mostrar un botón no autoriza escrituras.
MODULOS = (
    ("Obras", "main_view", "MainView"),
    ("Recursos", "resources_view", "ResourcesView"),
    ("Partidas", "partidas_view", "PartidasView"),
    ("APU", "apu_view", "APUView"),
    ("Presupuestos", "budget_view", "BudgetView"),
    ("Cotizaciones", "cotizaciones_view", "CotizacionesView"),
    ("Gastos", "expenses_view", "ExpensesView"),
    ("Comparar costos", "compare_view", "CompareView"),
    ("Reportes", "reportes_view", "ReportesView"),
)


def abrir_modulo(vista, destino):
    """Abre un destino permitido sin perder la identidad ni el rol actual."""
    for etiqueta, archivo, clase in MODULOS:
        if etiqueta == destino:
            # Importación diferida: evita que dos vistas se importen entre sí
            # durante el inicio y permite mantener cada pantalla independiente.
            modulo = import_module(f".{archivo}", package=__package__)
            constructor = getattr(modulo, clase)
            return constructor(vista.ventana, vista.usuario, vista.rol)
    raise ValueError("Módulo de navegación desconocido.")


def crear_menu_lateral(contenedor, vista, actual):
    """Genera el menú, marca la pantalla abierta y ofrece cierre de sesión.

    El contenedor pertenece a la pantalla activa. Cuando una vista se destruye,
    se destruye también su menú y la sincronización anterior se cancela con el
    mecanismo existente. El nuevo menú se construye desde el mismo catálogo,
    por lo que sus opciones y orden son idénticos en todos los módulos.
    """
    if actual not in {etiqueta for etiqueta, _, _ in MODULOS}:
        raise ValueError("Módulo activo desconocido.")

    # Ancho uniforme y fondo corporativo. La zona de usuario se reserva primero
    # en la parte inferior para mantener visible el botón de cierre de sesión.
    menu = tk.Frame(contenedor, bg=COLOR_BLANCO, width=170)
    menu.pack(side="left", fill="y")
    menu.pack_propagate(False)

    pie = tk.Frame(menu, bg=COLOR_BLANCO)
    pie.pack(side="bottom", fill="x")
    tk.Frame(pie, bg=COLOR_LINEA, height=1).pack(fill="x", padx=12)
    tk.Label(
        pie, text=f"Usuario: {vista.usuario}", bg=COLOR_BLANCO,
        fg=COLOR_TEXTO_SECUNDARIO, font=("Arial", 8),
        anchor="w", justify="left", wraplength=144,
    ).pack(fill="x", padx=12, pady=(8, 2))
    tk.Button(
        pie, text="Cerrar sesión", command=vista.cerrar_sesion,
        bg=COLOR_BLANCO, fg=COLOR_TEXTO, activebackground=COLOR_SELECCION,
        relief="flat", font=FUENTE_NORMAL_NEGRITA, cursor="hand2",
        anchor="w", padx=10, pady=6,
    ).pack(fill="x", padx=5, pady=(0, 8))

    tk.Label(
        menu, text="MENÚ PRINCIPAL", bg=COLOR_BLANCO,
        fg=COLOR_TEXTO_SECUNDARIO, font=("Arial", 8, "bold"),
    ).pack(anchor="w", padx=16, pady=(14, 8))

    # Cada callback captura su destino en el parámetro por defecto de lambda.
    # Esto evita que todos los botones acaben abriendo el último módulo.
    # La opción activa no tiene comando: pulsarla no reconstruye la pantalla
    # ni descarta un formulario. El sistema de protección de botones existente
    # revisa los cambios pendientes antes de navegar a otro módulo.
    for etiqueta, _, _ in MODULOS:
        seleccionado = etiqueta == actual
        comando = None if seleccionado else (
            lambda destino=etiqueta: abrir_modulo(vista, destino)
        )
        tk.Button(
            menu, text=etiqueta, command=comando,
            bg=COLOR_SELECCION if seleccionado else COLOR_BLANCO,
            fg=COLOR_PRINCIPAL if seleccionado else COLOR_TEXTO,
            activebackground=COLOR_SELECCION, relief="flat",
            anchor="w", padx=15, pady=6,
            font=FUENTE_NORMAL_NEGRITA if seleccionado else FUENTE_NORMAL,
            cursor="arrow" if seleccionado else "hand2",
        ).pack(fill="x", padx=4, pady=1)

    return menu
