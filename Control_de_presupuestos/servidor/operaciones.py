# Operaciones autorizadas para el servicio de catálogo.
# Gestiona los recursos, partidas y análisis de precios unitarios.

CATALOGO = [
    "activar_partida",
    "activar_recurso",
    "actualizar_cantidad_apu",
    "actualizar_partida",
    "actualizar_recurso",
    "agregar_partida",
    "agregar_recurso",
    "agregar_recurso_apu",
    "buscar_partidas",
    "buscar_recursos",
    "desactivar_partida",
    "desactivar_recurso",
    "eliminar_recurso_apu",
    "obtener_detalle_apu",
    "obtener_partidas",
    "obtener_partidas_activas",
    "obtener_partidas_presupuestables",
    "obtener_recursos",
    "obtener_recursos_activos",
    "obtener_total_apu"
]


# Operaciones autorizadas para el servicio de gestión.
# Incluye obras, presupuestos, gastos y cotizaciones.

GESTION = [
    "crear_proyecto_guiado",
    "obtener_codigos",
    "actualizar_gasto",
    "agregar_gasto",
    "agregar_obra",
    "agregar_presupuesto",
    "agregar_presupuesto_apu",
    "obtener_gastos",
    "obtener_partidas_obra",
    "obtener_obras",
    "obtener_panel_inicio",
    "obtener_presupuestos",
    "obtener_presupuestos_detallados",
    "obtener_resumen_costos",
    "obtener_resumen_partidas_obra",
    "obtener_total_gastos_obra",
    "obtener_total_presupuesto_obra",

    # Nuevas operaciones de cotizaciones.
    "agregar_cotizacion",
    "actualizar_cotizacion",
    "agregar_partida_cotizacion",
    "actualizar_partida_cotizacion",
    "eliminar_partida_cotizacion",
    "obtener_cotizaciones",
    "obtener_cotizacion_completa",
    "obtener_detalle_cotizacion",
    "obtener_totales_cotizacion",
    "cambiar_estado_cotizacion"
]


# Identifica las operaciones que solamente consultan datos.
# Gerencia puede ejecutar estas operaciones sin modificar
# la información almacenada en la base de datos.

LECTURA = {
    nombre
    for nombre in CATALOGO + GESTION
    if nombre.startswith(("obtener_", "buscar_"))
}
