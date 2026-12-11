"""
Carga de datos de demostración del sistema SEFEL.

Los valores se obtuvieron de las hojas APU y Presupuesto
RESUMEN del Excel de ejemplo entregado por la empresa.

Este archivo permite preparar una instalación nueva
sin registrar manualmente todos los recursos y partidas.
"""

import os
from pathlib import Path

# ==========================================================
# CONFIGURACIÓN DE LA BASE DE DATOS CENTRALIZADA
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent

os.environ["DJANGO_SETTINGS_MODULE"] = "servidor.settings"

import django

django.setup()

from sefel.database import obtener_conexion
from sefel.cotizaciones import crear_tablas_cotizaciones


# ==========================================================
# DATOS DE DEMOSTRACIÓN
# ==========================================================

# Cada partida contiene su código, nombre, unidad,
# cantidad presupuestada y recursos asociados.
#
# Cada recurso contiene:
# código, nombre, categoría, unidad, precio y consumo.

PARTIDAS = [

    (
        "DEMO-P001",
        "Obras preliminares",
        "GL",
        1,
        [
            ("DEMO-R001", "Replanteo y trazado",
             "Mano de obra", "GL", 100000, 1),

            ("DEMO-R002", "Camión tolva",
             "Equipo", "GL", 70000, 6),

            ("DEMO-R003", "Retroexcavadora",
             "Equipo", "HR", 40000, 8),

            ("DEMO-R004", "Jornal",
             "Mano de obra", "Día", 35000, 1),

            ("DEMO-R005", "Leyes sociales jornal",
             "Mano de obra", "GL", 12250, 1),
        ]
    ),

    (
        "DEMO-P002",
        "Radier G-20 e=10 cm + hormigón estampado",
        "M2",
        280,
        [
            ("DEMO-R006", "Hormigón G-20",
             "Material", "M3", 150000, 0.1),

            ("DEMO-R007", "Polietileno negro",
             "Material", "M2", 750, 1.2),

            ("DEMO-R008", "Malla Acma C-92",
             "Material", "UND", 25000, 1 / 13),

            ("DEMO-R009", "Insumos hormigón estampado",
             "Material", "M2", 3500, 1),

            ("DEMO-R010", "Sellador acrílico",
             "Material", "KG",
             3684.2105263157896,
             0.17301038062283736),

            ("DEMO-R011", "Base estabilizada e=20 cm",
             "Material", "M3", 30000, 0.24),

            ("DEMO-R012", "Pieza de madera 2x2",
             "Material", "UND", 1750, 0.06),

            ("DEMO-R013", "Pieza de madera 1x4",
             "Material", "UND", 1890, 0.07),

            ("DEMO-R014", 'Clavos 3"',
             "Material", "KG", 1230, 0.018),

            ("DEMO-R015", "Placa compactadora",
             "Equipo", "Día", 30000, 0.01),

            ("DEMO-R003", "Retroexcavadora",
             "Equipo", "HR", 40000, 0.025),

            ("DEMO-R016", "Trato mano de obra radier",
             "Mano de obra", "M2", 14000, 1),

            ("DEMO-R017", "Leyes sociales radier",
             "Mano de obra", "M2", 4900, 1),
        ]
    ),

    (
        "DEMO-P003",
        "Instalación solerilla tipo C",
        "ML",
        142,
        [
            ("DEMO-R018", "Solerilla tipo C MINVU",
             "Material", "UND", 4147, 1),

            ("DEMO-R019", "Arena",
             "Material", "M3", 21600, 0.06),

            ("DEMO-R020", "Gravilla",
             "Material", "M3", 32000, 0.07),

            ("DEMO-R021", "Cemento",
             "Material", "SAC", 5800, 0.8),

            ("DEMO-R022", "Flete",
             "Equipo", "GL", 250000 / 142, 1),

            ("DEMO-R023", "Trato mano de obra solerilla",
             "Mano de obra", "ML", 6000, 1),

            ("DEMO-R024", "Leyes sociales solerilla",
             "Mano de obra", "ML", 2100, 1),
        ]
    ),
]


# ==========================================================
# CARGA DE INFORMACIÓN
# ==========================================================

def cargar_datos_demo():
    """
    Registra los recursos, partidas, APU y cotización.

    Se utiliza una transacción para que los datos
    se guarden juntos o se reviertan si ocurre un error.

    Los códigos DEMO permiten distinguir los registros
    de demostración de los registros normales.
    """

    crear_tablas_cotizaciones()

    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with obtener_conexion() as conexion:

        conexion.execute("BEGIN IMMEDIATE")

        # Verificamos si la demostración ya fue cargada.

        conexion.execute("""
            CREATE TABLE IF NOT EXISTS cargas_demo (
                identificador TEXT PRIMARY KEY
            )
        """)

        # Recuperamos el resultado de la consulta.
        existente = conexion.execute("""
            SELECT identificador
            FROM cargas_demo
            WHERE identificador = ?
        """, ("SEFEL_EXCEL_326",)).fetchone()

        if existente:

            print("Los datos de demostración ya existen.")
            return

        detalles = []

        # Recorremos las tres partidas del Excel.

        for codigo, nombre, unidad, cantidad, recursos in PARTIDAS:

            cursor = conexion.execute("""
                INSERT INTO partidas (
                    codigo, nombre, descripcion,
                    unidad, activo
                )
                VALUES (?, ?, ?, ?, 1)
            """, (
                codigo,
                nombre,
                "Partida de demostración Excel SEFEL",
                unidad
            ))

            partida_id = cursor.lastrowid

            costo_unitario = 0

            # Registramos los recursos asociados al APU.

            for recurso in recursos:

                (
                    codigo_r,
                    nombre_r,
                    categoria,
                    unidad_r,
                    precio,
                    consumo
                ) = recurso

                # Algunos recursos se utilizan en más
                # de una partida, como la retroexcavadora.

                fila = conexion.execute("""
                    SELECT id
                    FROM recursos
                    WHERE codigo = ?
                """, (codigo_r,)).fetchone()

                # Comprobamos la condición requerida antes de continuar.
                if fila is None:

                    cursor = conexion.execute("""
                        INSERT INTO recursos (
                            codigo, nombre, categoria,
                            unidad, precio_unitario, activo
                        )
                        VALUES (?, ?, ?, ?, ?, 1)
                    """, (
                        codigo_r,
                        nombre_r,
                        categoria,
                        unidad_r,
                        precio
                    ))

                    recurso_id = cursor.lastrowid

                else:

                    recurso_id = fila[0]

                # Asociamos el recurso con su partida.

                conexion.execute("""
                    INSERT INTO apu_detalle (
                        partida_id,
                        recurso_id,
                        cantidad
                    )
                    VALUES (?, ?, ?)
                """, (
                    partida_id,
                    recurso_id,
                    consumo
                ))

                costo_unitario += precio * consumo

            detalles.append((
                partida_id,
                codigo,
                nombre,
                unidad,
                cantidad,
                costo_unitario
            ))

            print(f"Partida registrada: {nombre}")

        # ==================================================
        # REGISTRO DE LA OBRA
        # ==================================================

        conexion.execute("""
            INSERT INTO obras (
                nombre,
                descripcion
            )
            VALUES (?, ?)
        """, (
            "Pavimentación y hormigón estampado - DEMO",
            "Obra de demostración basada en el Excel SEFEL."
        ))

        # ==================================================
        # REGISTRO DE LA COTIZACIÓN
        # ==================================================

        # El Excel no contiene antecedentes del cliente.
        # Utilizamos un nombre claramente identificado
        # como demostración, sin inventar datos personales.

        cursor = conexion.execute("""
            INSERT INTO cotizaciones (
                cliente,
                proyecto,
                fecha,
                vigencia,
                gastos_generales,
                utilidad,
                iva,
                estado,
                consideraciones
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "Cliente de demostración",
            "Retiro de escombros, construcción de pavimento "
            "y hormigón estampado",
            "2026-04-16",
            7,
            12,
            15,
            19,
            "En elaboración",
            "Demostración académica basada en la "
            "cotización de referencia N.º 326 de SEFEL."
        ))

        cotizacion_id = cursor.lastrowid

        # Registramos las partidas y sus precios históricos.

        for detalle in detalles:

            # Insertamos los datos en la base de datos.
            conexion.execute("""
                INSERT INTO cotizacion_detalle (
                    cotizacion_id,
                    partida_id,
                    codigo,
                    nombre,
                    unidad,
                    cantidad,
                    precio_unitario
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (cotizacion_id, *detalle))

        # Marcamos la carga como completada para evitar
        # que se vuelva a insertar al reiniciar el sistema.

        conexion.execute("""
            INSERT INTO cargas_demo (identificador)
            VALUES (?)
        """, ("SEFEL_EXCEL_326",))

        print()
        print("Carga de demostración completada.")
        print(f"Cotización generada: {cotizacion_id}")


# ==========================================================
# EJECUCIÓN DIRECTA DEL ARCHIVO
# ==========================================================

if __name__ == "__main__":

    # Comprobamos la condición requerida antes de continuar.
    if not (BASE_DIR / "servidor.db").exists():

        print("Primero debe inicializar el servidor SEFEL.")

    else:

        cargar_datos_demo()
