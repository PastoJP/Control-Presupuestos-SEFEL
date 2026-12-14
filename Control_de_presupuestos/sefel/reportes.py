from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from . import cliente_api as api
from .pdf_cotizacion import moneda, generar_pdf_cotizacion


# ==========================================================
# COLORES CORPORATIVOS
# ==========================================================

ROJO = colors.HexColor("#C62828")
GRIS = colors.HexColor("#F4F4F4")
BLANCO = colors.white


# ==========================================================
# GENERADOR GENERAL DE REPORTES
# ==========================================================

def generar_reporte(
    ruta,
    titulo,
    encabezados,
    filas,
    anchos,
    observaciones=None
):
    """
    Genera un reporte PDF utilizando una estructura común.

    Esta función permite reutilizar el mismo diseño para
    diferentes reportes, evitando repetir código.

    Utilizamos orientación horizontal para disponer de
    suficiente espacio para las tablas.
    """

    # Configuramos el documento PDF (documento).
    documento = SimpleDocTemplate(
        ruta,
        pagesize=landscape(A4),
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=35
    )

    estilos = getSampleStyleSheet()

    estilos["Title"].textColor = ROJO

    estilos["Normal"].fontSize = 9
    estilos["Normal"].leading = 12

    elementos = []

    # Encabezado corporativo del documento.

    elementos.append(
        Paragraph(
            "SEFEL | Ingeniería y Construcciones",
            estilos["Title"]
        )
    )

    elementos.append(
        Paragraph(
            escape(titulo),
            estilos["Heading1"]
        )
    )

    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")

    elementos.append(
        Paragraph(
            f"Fecha de generación: {fecha}",
            estilos["Normal"]
        )
    )

    elementos.append(Spacer(1, 15))

    # Convertimos los valores en párrafos para permitir
    # que los textos largos se ajusten dentro de las celdas.

    datos = [encabezados]

    for fila in filas:

        datos.append([
            Paragraph(
                escape(str(valor)),
                estilos["Normal"]
            )
            for valor in fila
        ])

    # repeatRows mantiene visible el encabezado cuando
    # el reporte ocupa más de una página.

    tabla = Table(
        datos,
        colWidths=anchos,
        repeatRows=1
    )

    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ROJO),
        ("TEXTCOLOR", (0, 0), (-1, 0), BLANCO),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [BLANCO, GRIS]),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7)
    ]))

    elementos.append(tabla)

    elementos.append(Spacer(1, 15))

    elementos.append(
        Paragraph(
            f"Total de registros: {len(filas)}",
            estilos["Normal"]
        )
    )

    # Las observaciones permiten incluir subtotales
    # o información adicional dependiendo del reporte.

    if observaciones:

        elementos.append(Spacer(1, 10))

        for observacion in observaciones:

            elementos.append(
                Paragraph(
                    escape(str(observacion)),
                    estilos["Normal"]
                )
            )

            elementos.append(Spacer(1, 4))

    # Pie de página reutilizado en todos los reportes.

    # Encapsula la operación de pie pagina dentro de reportes para separar esta responsabilidad del resto del flujo.
    def pie_pagina(canvas, doc):

        canvas.saveState()

        ancho, alto = landscape(A4)

        canvas.setStrokeColor(ROJO)

        canvas.line(
            30, 28,
            ancho - 30, 28
        )

        canvas.setFont("Helvetica", 8)

        canvas.drawString(
            30, 16,
            "SEFEL | Sistema de control de presupuestos"
        )

        canvas.drawRightString(
            ancho - 30,
            16,
            f"Página {doc.page}"
        )

        canvas.restoreState()

    # Construimos el archivo PDF con los elementos preparados.
    documento.build(
        elementos,
        onFirstPage=pie_pagina,
        onLaterPages=pie_pagina
    )


# ==========================================================
# REPORTE 1: LISTADO DE RECURSOS
# ==========================================================

def reporte_recursos(ruta):
    """
    Consulta el maestro de recursos y genera un listado
    con sus características, precios y estados.
    """

    # Obtenemos recursos.
    recursos = api.obtener_recursos()

    filas = []

    for recurso in recursos:

        filas.append([
            recurso[1],
            recurso[2],
            recurso[3],
            recurso[4],
            moneda(recurso[5]),
            "Activo" if recurso[6] else "Inactivo"
        ])

    generar_reporte(
        ruta,
        "Listado de recursos",
        [
            "Código",
            "Descripción",
            "Categoría",
            "Unidad",
            "Precio unitario",
            "Estado"
        ],
        filas,
        [100, 220, 125, 80, 130, 90]
    )


# ==========================================================
# REPORTE 2: DETALLE DE APU
# ==========================================================

def reporte_apu(ruta, partida_id, nombre_partida):
    """
    Genera el detalle del análisis de precios unitarios.

    Incluye los recursos utilizados, sus cantidades,
    precios unitarios, costos parciales y subtotales
    agrupados por categoría.
    """

    # Obtenemos detalle APU.
    detalles = api.obtener_detalle_apu(partida_id)

    filas = []

    subtotales = {}

    for detalle in detalles:

        categoria = detalle[4]

        subtotal = detalle[8]

        filas.append([
            detalle[2],
            detalle[3],
            categoria,
            detalle[5],
            f"{detalle[6]:g}",
            moneda(detalle[7]),
            moneda(subtotal)
        ])

        # Acumulamos los costos por categoría.

        subtotales[categoria] = (
            subtotales.get(categoria, 0) + subtotal
        )

    observaciones = []

    for categoria, subtotal in subtotales.items():

        observaciones.append(
            f"Subtotal {categoria}: {moneda(subtotal)}"
        )

    total = sum(subtotales.values())

    observaciones.append(
        f"COSTO DIRECTO UNITARIO: {moneda(total)}"
    )

    generar_reporte(
        ruta,
        f"Detalle APU - {nombre_partida}",
        [
            "Código",
            "Recurso",
            "Categoría",
            "Unidad",
            "Consumo",
            "P. unitario",
            "Costo parcial"
        ],
        filas,
        [85, 190, 110, 65, 65, 110, 120],
        observaciones
    )


# ==========================================================
# REPORTE 3: LISTADO DE PARTIDAS
# ==========================================================

def reporte_partidas(ruta):
    """
    Consulta las partidas registradas y verifica si cada
    una tiene un APU asociado.

    También muestra el costo directo unitario calculado
    utilizando los recursos de cada partida.
    """

    # Obtenemos partidas.
    partidas = api.obtener_partidas()

    filas = []

    for partida in partidas:

        partida_id = partida[0]

        # Obtenemos detalle APU.
        detalles = api.obtener_detalle_apu(
            partida_id
        )

        costo = sum(
            detalle[8] for detalle in detalles
        )

        filas.append([
            partida[1],
            partida[2],
            partida[4],
            "Sí" if detalles else "No",
            moneda(costo),
            "Activa" if partida[5] else "Inactiva"
        ])

    generar_reporte(
        ruta,
        "Listado de partidas",
        [
            "Código",
            "Nombre",
            "Unidad",
            "APU asociado",
            "Costo directo unitario",
            "Estado"
        ],
        filas,
        [100, 240, 75, 100, 145, 85]
    )


# ==========================================================
# REPORTE 4: PRESUPUESTO DETALLADO
# ==========================================================

def reporte_presupuesto_detallado(ruta, cotizacion_id):
    """
    Genera un presupuesto detallado a partir de una
    cotización registrada.

    Reutilizamos el generador PDF existente porque ya
    contiene antecedentes, partidas, cantidades,
    precios unitarios, subtotales y total general.
    """

    # Obtenemos cotizaciones.
    cotizaciones = api.obtener_cotizaciones()

    cotizacion = next(
        (
            fila for fila in cotizaciones
            if fila[0] == cotizacion_id
        ),
        None
    )

    # Comprobamos la condición requerida antes de continuar.
    if cotizacion is None:

        raise ValueError(
            "No se encontró la cotización seleccionada."
        )

    # Obtenemos detalle cotizacion.
    detalles = api.obtener_detalle_cotizacion(
        cotizacion_id
    )

    # Obtenemos totales cotizacion.
    totales = api.obtener_totales_cotizacion(
        cotizacion_id
    )

    # Comprobamos la condición requerida antes de continuar.
    if not detalles:

        raise ValueError(
            "La cotización no contiene partidas."
        )

    generar_pdf_cotizacion(
        ruta,
        cotizacion,
        detalles,
        totales
    )


# ==========================================================
# REPORTE 5: RESUMEN DE PRESUPUESTOS
# ==========================================================

def reporte_resumen_presupuestos(ruta):
    """
    Genera un resumen general de las cotizaciones.

    Permite consultar el identificador, fecha, proyecto,
    cliente, estado y monto total de cada presupuesto.
    """

    # Obtenemos cotizaciones.
    cotizaciones = api.obtener_cotizaciones()

    filas = []

    resumen_estados = {}

    for cotizacion in cotizaciones:

        identificador = cotizacion[0]

        # Obtenemos totales cotizacion.
        totales = api.obtener_totales_cotizacion(
            identificador
        )

        estado = cotizacion[8]

        total = totales["total"]

        filas.append([
            identificador,
            cotizacion[3],
            cotizacion[2],
            cotizacion[1],
            estado,
            moneda(total)
        ])

        # Separamos los montos según el estado para no
        # confundir ofertas aprobadas con canceladas.

        resumen_estados[estado] = (
            resumen_estados.get(estado, 0) + total
        )

    observaciones = []

    for estado, total in resumen_estados.items():

        observaciones.append(
            f"Total {estado}: {moneda(total)}"
        )

    generar_reporte(
        ruta,
        "Resumen de presupuestos",
        [
            "N.º",
            "Fecha",
            "Proyecto",
            "Cliente",
            "Estado",
            "Total"
        ],
        filas,
        [50, 95, 195, 155, 115, 135],
        observaciones
    )
