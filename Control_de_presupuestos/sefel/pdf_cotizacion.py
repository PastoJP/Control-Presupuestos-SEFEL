from datetime import date, timedelta
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER, TA_RIGHT

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether
)

from .datos_empresa import (
    NOMBRE_EMPRESA,
    RUT_EMPRESA,
    DIRECCION_EMPRESA,
    TELEFONO_EMPRESA,
    CORREO_EMPRESA
)



# ==========================================================
# COLORES CORPORATIVOS
# ==========================================================

ROJO = colors.HexColor("#C62828")
NEGRO = colors.HexColor("#171717")
GRIS = colors.HexColor("#F4F4F4")
BLANCO = colors.white


# ==========================================================
# FORMATO MONETARIO
# ==========================================================

def moneda(valor):
    """
    Convierte un número al formato monetario chileno.

    Ejemplo:
    127000.50 se transforma en $ 127.000,50.
    """

    texto = f"{float(valor):,.2f}"

    texto = (
        texto.replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )

    return f"$ {texto}"


# ==========================================================
# GENERACIÓN DE COTIZACIONES PDF
# ==========================================================

from .archivo_pdf import pdf_seguro


@pdf_seguro
def generar_pdf_cotizacion(
    ruta,
    cotizacion,
    detalles,
    totales
):
    """
    Genera una cotización PDF basada en la estructura
    del Excel proporcionado por SEFEL.

    Recibe los datos desde la API, por lo que no necesita
    conectarse directamente a la base de datos.
    """

    # Extraemos los antecedentes de la cotización.

    # Recuperamos los campos originales de la cotización.

    (
        identificador,
        cliente,
        proyecto,
        fecha,
        vigencia,
        porcentaje_gg,
        porcentaje_utilidad,
        porcentaje_iva,
        estado
    ) = cotizacion[:9]

    # Recuperamos los nuevos antecedentes del cliente.
    # Si recibimos un registro con el formato anterior,
    # utilizamos valores vacíos.

    adicionales = list(cotizacion[9:14])

    adicionales += [""] * (5 - len(adicionales))

    (
        rut_cliente,
        direccion_cliente,
        telefono_cliente,
        correo_cliente,
        consideraciones_cliente
    ) = adicionales


    # Calculamos el vencimiento según la fecha registrada
    # y la cantidad de días de vigencia.

    fecha_registro = date.fromisoformat(fecha)

    vencimiento = fecha_registro + timedelta(
        days=int(vigencia)
    )

    # Configuración de la página y sus márgenes.

    documento = SimpleDocTemplate(
        ruta,
        pagesize=A4,
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=40
    )

    estilos = getSampleStyleSheet()

    estilos["Normal"].fontSize = 9
    estilos["Normal"].leading = 12

    estilos["Title"].textColor = ROJO

    estilos["Heading2"].textColor = NEGRO

    estilos["Heading1"].alignment = TA_CENTER

    estilos["Heading1"].fontSize = 16

    estilos["Normal"].spaceAfter = 3

    # Estilo utilizado para los valores monetarios.

    estilo_derecha = estilos["Normal"].clone(
        "Derecha"
    )

    estilo_derecha.alignment = TA_RIGHT

    # Estilo utilizado para las firmas.

    estilo_centro = estilos["Normal"].clone(
        "Centro"
    )

    estilo_centro.alignment = TA_CENTER

    elementos = []

    # Función auxiliar que protege los textos ingresados
    # por el usuario antes de incorporarlos al documento.

    def texto(valor, estilo=None):

        return Paragraph(
            escape(str(valor)),
            estilo or estilos["Normal"]
        )


    # ======================================================
    # ENCABEZADO CORPORATIVO
    # ======================================================

    encabezado = Table(
        [[
            Paragraph(
                "<b>SEFEL</b>",
                estilos["Title"]
            ),
            texto(
                "Ingeniería y Construcciones",
                estilo_derecha
            )
        ]],
        colWidths=[180, 343]
    )

    encabezado.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -1), 2, ROJO)
    ]))

    elementos.append(encabezado)

    elementos.append(Spacer(1, 12))

    elementos.append(
        Paragraph(
            "C O T I Z A C I Ó N",
            estilos["Heading1"]
        )
    )


    # ======================================================
    # IDENTIFICACIÓN Y VIGENCIA
    # ======================================================

    antecedentes = [
        f"N.º cotización: {identificador:04d}",
        f"Fecha: {fecha_registro.strftime('%d-%m-%Y')}",
        f"COTIZACIÓN VÁLIDA POR {vigencia} DÍAS",
        f"Vencimiento: {vencimiento.strftime('%d-%m-%Y')}",
        f"Estado: {estado}"
    ]

    for antecedente in antecedentes:

        elementos.append(
            texto(antecedente, estilo_derecha)
        )

    elementos.append(Spacer(1, 12))


    # ======================================================
    # DATOS DE LA EMPRESA Y DEL CLIENTE
    # ======================================================

    # Los datos corporativos provienen del Excel.
    # Los campos que todavía no se encuentran registrados
    # se muestran con un guion.

    # Los datos de la empresa se obtienen desde
    # el archivo de configuración corporativa.

    datos_empresa = [
        ["Datos empresa"],
        [texto(f"Nombre: {NOMBRE_EMPRESA}")],
        [texto(f"Dirección: {DIRECCION_EMPRESA or '—'}")],
        [texto(f"RUT: {RUT_EMPRESA or '—'}")],
        [texto(f"Teléfono: {TELEFONO_EMPRESA or '—'}")],
        [texto(f"Correo: {CORREO_EMPRESA or '—'}")]
    ]

    # Los datos del cliente provienen de la cotización
    # almacenada en la base de datos del servidor.

    datos_cliente = [
        ["Datos cliente"],
        [texto(f"Nombre: {cliente}")],
        [texto(f"Dirección: {direccion_cliente or '—'}")],
        [texto(f"RUT: {rut_cliente or '—'}")],
        [texto(f"Teléfono: {telefono_cliente or '—'}")],
        [texto(f"Correo: {correo_cliente or '—'}")]
    ]


    # Construimos la tabla del reporte (tabla empresa).
    tabla_empresa = Table(
        datos_empresa,
        colWidths=[250]
    )

    # Construimos la tabla del reporte (tabla cliente).
    tabla_cliente = Table(
        datos_cliente,
        colWidths=[250]
    )

    estilo_datos = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ROJO),
        ("TEXTCOLOR", (0, 0), (-1, 0), BLANCO),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 1), (-1, -1), GRIS),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5)
    ])

    tabla_empresa.setStyle(estilo_datos)

    tabla_cliente.setStyle(estilo_datos)

    # Construimos la tabla del reporte (bloque datos).
    bloque_datos = Table(
        [[tabla_empresa, tabla_cliente]],
        colWidths=[261.5, 261.5]
    )

    bloque_datos.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0)
    ]))

    elementos.append(bloque_datos)

    elementos.append(Spacer(1, 15))


    # ======================================================
    # DESCRIPCIÓN GENERAL DEL PROYECTO
    # ======================================================

    tabla_proyecto = Table(
        [[texto(proyecto.upper())]],
        colWidths=[523]
    )

    tabla_proyecto.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GRIS),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
    ]))

    elementos.append(tabla_proyecto)

    elementos.append(Spacer(1, 8))


    # ======================================================
    # TABLA DE PARTIDAS
    # ======================================================

    # Cada partida conserva el precio unitario registrado
    # al incorporarse a la cotización.

    filas = [[
        "Ítem",
        "Descripción",
        "Unid.",
        "Cant.",
        "Valor unit.",
        "Valor total"
    ]]

    for numero, detalle in enumerate(detalles, start=1):

        (
            detalle_id,
            partida_id,
            codigo,
            nombre,
            unidad,
            cantidad,
            precio_unitario,
            subtotal
        ) = detalle

        filas.append([
            str(numero),
            texto(f"{codigo} - {nombre}"),
            texto(unidad),
            texto(f"{cantidad:g}", estilo_derecha),
            texto(moneda(precio_unitario), estilo_derecha),
            texto(moneda(subtotal), estilo_derecha)
        ])

    # Construimos la tabla del reporte (tabla partidas).
    tabla_partidas = Table(
        filas,
        colWidths=[32, 173, 40, 58, 110, 110],
        repeatRows=1
    )

    tabla_partidas.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ROJO),
        ("TEXTCOLOR", (0, 0), (-1, 0), BLANCO),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("ALIGN", (0, 1), (0, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [BLANCO, GRIS]),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7)
    ]))

    elementos.append(tabla_partidas)

    elementos.append(Spacer(1, 15))


    # ======================================================
    # RESUMEN ECONÓMICO
    # ======================================================

    # Utilizamos los totales entregados por el servidor.
    # Así evitamos realizar cálculos diferentes en el PDF.

    resumen = [
        [
            "COSTO DIRECTO",
            "",
            moneda(totales["costo_directo"])
        ],
        [
            "GG",
            f"{porcentaje_gg:g}%",
            moneda(totales["gastos_generales"])
        ],
        [
            "UTILIDAD",
            f"{porcentaje_utilidad:g}%",
            moneda(totales["utilidad"])
        ],
        [
            "NETO",
            "",
            moneda(totales["neto"])
        ],
        [
            "IVA",
            f"{porcentaje_iva:g}%",
            moneda(totales["iva"])
        ],
        [
            "TOTAL",
            "",
            moneda(totales["total"])
        ]
    ]

    # Construimos la tabla del reporte (tabla resumen).
    tabla_resumen = Table(
        resumen,
        colWidths=[115, 50, 120],
        hAlign="RIGHT"
    )

    tabla_resumen.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ("BACKGROUND", (0, 0), (-1, -2), GRIS),
        ("BACKGROUND", (0, -1), (-1, -1), ROJO),
        ("TEXTCOLOR", (0, -1), (-1, -1), BLANCO),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6)
    ]))

    # Evitamos dividir el resumen económico entre páginas.

    elementos.append(
        KeepTogether([tabla_resumen])
    )

    elementos.append(Spacer(1, 18))


    # ======================================================
    # CONSIDERACIONES
    # ======================================================

    consideraciones = [
        f"Vigencia de la cotización: {vigencia} días.",
        "Valores expresados en pesos chilenos."
    ]
     # Incorporamos las observaciones comerciales
    # registradas por el administrador.

    if consideraciones_cliente:

        for linea in consideraciones_cliente.splitlines():

            if linea.strip():

                consideraciones.append(linea.strip())


    if estado == "En elaboración":

        consideraciones.append(
            "Documento preliminar, pendiente de emisión."
        )

    elif estado == "No aplica":

        consideraciones.append(
            "Cotización cancelada y sin validez comercial."
        )

    elif estado == "Aprobado":

        consideraciones.append(
            "Cotización registrada como aprobada."
        )

    contenido_consideraciones = [
        Paragraph(
            "<b>Consideraciones:</b>",
            estilos["Normal"]
        )
    ]

    for consideracion in consideraciones:

        contenido_consideraciones.append(
            texto(consideracion)
        )

    # Construimos la tabla del reporte (tabla consideraciones).
    tabla_consideraciones = Table(
        [[contenido_consideraciones]],
        colWidths=[523]
    )

    tabla_consideraciones.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
    ]))

    elementos.append(tabla_consideraciones)


    # ======================================================
    # ESPACIOS PARA FIRMAS
    # ======================================================

    # Las líneas permiten firmar el documento impreso.
    # No corresponden a firmas electrónicas.

    firmas = Table(
        [
            ["", "", ""],
            [
                texto("Firma de la empresa", estilo_centro),
                "",
                texto("Firma del cliente", estilo_centro)
            ]
        ],
        colWidths=[220, 83, 220],
        rowHeights=[35, 20]
    )

    firmas.setStyle(TableStyle([
        ("LINEABOVE", (0, 1), (0, 1), 0.7, NEGRO),
        ("LINEABOVE", (2, 1), (2, 1), 0.7, NEGRO),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
    ]))

    elementos.append(
        KeepTogether([
            Spacer(1, 15),
            firmas
        ])
    )


    # ======================================================
    # PIE DE PÁGINA
    # ======================================================

    def pie_pagina(canvas, doc):

        canvas.saveState()

        ancho, alto = A4

        canvas.setStrokeColor(ROJO)

        canvas.line(
            30, 30,
            ancho - 30, 30
        )

        canvas.setFont("Helvetica", 8)

        canvas.drawString(
            30, 18,
            f"SEFEL LTDA. | Cotización N.º {identificador:04d}"
        )

        canvas.drawRightString(
            ancho - 30,
            18,
            f"Página {doc.page}"
        )

        canvas.restoreState()


    # Construcción final del documento PDF.

    documento.build(
        elementos,
        onFirstPage=pie_pagina,
        onLaterPages=pie_pagina
    )
