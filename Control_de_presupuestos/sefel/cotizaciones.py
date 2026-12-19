import math
from datetime import date

from .database import obtener_conexion


# ==========================================================
# CREACIÓN DE TABLAS DE COTIZACIONES
# ==========================================================

def crear_tablas_cotizaciones():
    """
    Crea las tablas necesarias para almacenar las cotizaciones.

    Se utilizan dos tablas para separar los datos generales
    de la cotización de las partidas que la componen.

    IF NOT EXISTS evita eliminar o reemplazar datos existentes.
    """

    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with obtener_conexion() as conexion:
        conexion.execute("BEGIN IMMEDIATE")

        # Creamos la estructura de almacenamiento si corresponde.
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS cotizaciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente TEXT NOT NULL,
                proyecto TEXT NOT NULL,
                fecha TEXT NOT NULL,
                vigencia INTEGER NOT NULL DEFAULT 7,
                gastos_generales REAL NOT NULL DEFAULT 12,
                utilidad REAL NOT NULL DEFAULT 15,
                iva REAL NOT NULL DEFAULT 19,
                estado TEXT NOT NULL DEFAULT 'En elaboración',

                CHECK (vigencia > 0),

                CHECK (estado IN (
                    'En elaboración',
                    'Emitido',
                    'Aprobado',
                    'No aplica'
                ))
            )
        """)

        # Creamos la estructura de almacenamiento si corresponde.
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS cotizacion_detalle (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cotizacion_id INTEGER NOT NULL,
                partida_id INTEGER NOT NULL,
                codigo TEXT NOT NULL,
                nombre TEXT NOT NULL,
                unidad TEXT NOT NULL,
                cantidad REAL NOT NULL CHECK (cantidad > 0),
                precio_unitario REAL NOT NULL
                    CHECK (precio_unitario >= 0),

                FOREIGN KEY (cotizacion_id)
                    REFERENCES cotizaciones(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (partida_id)
                    REFERENCES partidas(id),

                UNIQUE (cotizacion_id, partida_id)
            )
        """)
        # Consultamos las columnas existentes para actualizar
        # la base de datos sin eliminar registros anteriores.

        columnas = {
            fila[1]
            for fila in conexion.execute(
                "PRAGMA table_info(cotizaciones)"
            ).fetchall()
        }

        # Nuevos antecedentes asociados a cada cotización.
        campos_nuevos = (
            "rut_cliente",
            "direccion_cliente",
            "telefono_cliente",
            "correo_cliente",
            "consideraciones"
        )

        # ALTER TABLE agrega las columnas que todavía
        # no existen. Los registros antiguos conservan
        # sus datos y reciben valores vacíos por defecto.

        for campo in campos_nuevos:

            # Comprobamos la condición requerida antes de continuar.
            if campo not in columnas:

                conexion.execute(
                    f"ALTER TABLE cotizaciones "
                    f"ADD COLUMN {campo} "
                    f"TEXT NOT NULL DEFAULT ''"
                )

        # ==================================================
        # VINCULACIÓN DE COTIZACIONES CON OBRAS
        # ==================================================

        # Permite identificar la obra asociada a una
        # cotización aprobada.

        if "obra_id" not in columnas:

            # Modificamos la estructura de la tabla.
            conexion.execute("""
                ALTER TABLE cotizaciones
                ADD COLUMN obra_id INTEGER
                REFERENCES obras(id)
            """)

        # Consultamos las columnas de presupuestos para
        # identificar el origen de cada partida traspasada.

        columnas_presupuestos = {
            fila[1]
            for fila in conexion.execute(
                "PRAGMA table_info(presupuestos)"
            ).fetchall()
        }

        # Comprobamos la condición requerida antes de continuar.
        if "cotizacion_id" not in columnas_presupuestos:

            # Modificamos la estructura de la tabla.
            conexion.execute("""
                ALTER TABLE presupuestos
                ADD COLUMN cotizacion_id INTEGER
                REFERENCES cotizaciones(id)
            """)

        # Este índice impide registrar dos veces la misma
        # partida procedente de una misma cotización.

        conexion.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
                idx_presupuesto_cotizacion_partida
            ON presupuestos (
                cotizacion_id,
                partida_id
            )
            WHERE cotizacion_id IS NOT NULL
        """)

# ==========================================================
# VALIDACIÓN DE DATOS NUMÉRICOS
# ==========================================================

def validar_numero(valor, nombre, minimo=0):
    """
    Convierte un dato a número y comprueba que sea válido.

    Evita almacenar números negativos, infinitos o valores
    que puedan provocar errores en los cálculos.
    """

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        numero = float(valor)
    except (ValueError, TypeError):
        raise ValueError(f"{nombre} debe ser un número.")

    # Comprobamos la condición requerida antes de continuar.
    if not math.isfinite(numero) or numero < minimo:
        raise ValueError(f"{nombre} contiene un valor inválido.")

    return numero


# ==========================================================
# CREACIÓN DE COTIZACIONES
# ==========================================================

def agregar_cotizacion(
    cliente,
    proyecto,
    vigencia=7,
    gastos_generales=12,
    utilidad=15,
    rut_cliente="",
    direccion_cliente="",
    telefono_cliente="",
    correo_cliente="",
    consideraciones=""
):
    """
    Registra una cotización junto con los antecedentes
    comerciales y de contacto del cliente.

    Los campos adicionales son opcionales para mantener
    la compatibilidad con las operaciones anteriores.
    """

    cliente = cliente.strip()
    proyecto = proyecto.strip()

    # Comprobamos la condición requerida antes de continuar.
    if not cliente or not proyecto:

        raise ValueError(
            "Debe ingresar el cliente y el proyecto."
        )

    vigencia = validar_numero(
        vigencia, "Vigencia", 1
    )

    # Comprobamos la condición requerida antes de continuar.
    if not vigencia.is_integer():

        raise ValueError(
            "La vigencia debe expresarse en días enteros."
        )

    gastos_generales = validar_numero(
        gastos_generales, "Gastos generales"
    )

    utilidad = validar_numero(
        utilidad, "Utilidad"
    )

    # Guardamos los antecedentes utilizando parámetros
    # SQL para evitar concatenar datos del usuario.

    with obtener_conexion() as conexion:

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
                rut_cliente,
                direccion_cliente,
                telefono_cliente,
                correo_cliente,
                consideraciones
            )
            VALUES (
                ?, ?, ?, ?, ?, ?,
                19, 'En elaboración',
                ?, ?, ?, ?, ?
            )
        """, (
            cliente,
            proyecto,
            date.today().isoformat(),
            int(vigencia),
            gastos_generales,
            utilidad,
            rut_cliente.strip(),
            direccion_cliente.strip(),
            telefono_cliente.strip(),
            correo_cliente.strip(),
            consideraciones.strip()
        ))

        return cursor.lastrowid

# ==========================================================
# CONTROL DE EDICIÓN
# ==========================================================

def verificar_cotizacion_editable(conexion, cotizacion_id):
    """
    Comprueba que la cotización exista y esté en elaboración.

    Esta validación protege las cotizaciones emitidas,
    aprobadas o canceladas contra modificaciones posteriores.
    """

    # Recuperamos el resultado de la consulta.
    fila = conexion.execute("""
        SELECT estado
        FROM cotizaciones
        WHERE id = ?
    """, (cotizacion_id,)).fetchone()

    # Comprobamos la condición requerida antes de continuar.
    if fila is None:
        raise ValueError("La cotización no existe.")

    if fila[0] != "En elaboración":
        raise ValueError(
            "Solo se pueden modificar cotizaciones en elaboración."
        )


# ==========================================================
# AGREGAR PARTIDAS A UNA COTIZACIÓN
# ==========================================================

def agregar_partida_cotizacion(
    cotizacion_id,
    partida_id,
    cantidad
):
    """
    Agrega una partida utilizando el costo de su APU.

    El precio se obtiene desde la base de datos y no desde
    la interfaz, evitando que el cliente pueda alterarlo.

    Se guarda una copia del precio unitario para conservar
    el valor histórico de la cotización.
    """

    cantidad = validar_numero(cantidad, "Cantidad")

    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor que cero.")

    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with obtener_conexion() as conexion:

        # Bloquea temporalmente otras escrituras para mantener
        # la consistencia durante la operación.
        conexion.execute("BEGIN IMMEDIATE")

        verificar_cotizacion_editable(
            conexion, cotizacion_id
        )

        # Recuperamos el resultado de la consulta.
        partida = conexion.execute("""
            SELECT
                p.codigo,
                p.nombre,
                p.unidad,
                SUM(a.cantidad * r.precio_unitario)
            FROM partidas p
            INNER JOIN apu_detalle a
                ON a.partida_id = p.id
            INNER JOIN recursos r
                ON r.id = a.recurso_id
            WHERE p.id = ?
                AND p.activo = 1
            GROUP BY p.id
            HAVING MIN(r.activo) = 1
        """, (partida_id,)).fetchone()

        # Comprobamos la condición requerida antes de continuar.
        if partida is None:
            raise ValueError(
                "La partida debe estar activa y tener un APU "
                "con recursos activos."
            )

        codigo, nombre, unidad, precio = partida

        precio = validar_numero(precio, "Precio unitario")
        from .validaciones import resultado_monetario
        resultado_monetario(cantidad*precio,"Subtotal")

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
        """, (
            cotizacion_id,
            partida_id,
            codigo,
            nombre,
            unidad,
            cantidad,
            precio
        ))
        from .validaciones import resultado_monetario
        resultado_monetario(_consultar_totales_cotizacion(conexion,cotizacion_id)["total"],"Total cotización")


# ==========================================================
# MODIFICAR DATOS GENERALES
# ==========================================================

def actualizar_cotizacion(
    cotizacion_id,
    cliente,
    proyecto,
    vigencia,
    gastos_generales,
    utilidad,
    rut_cliente=None,
    direccion_cliente=None,
    telefono_cliente=None,
    correo_cliente=None,
    consideraciones=None
):
    """
    Permite editar los antecedentes de una cotización
    mientras permanezca en elaboración.

    Conserva los datos adicionales cuando una operación
    anterior no los proporciona.
    """

    cliente = cliente.strip()
    proyecto = proyecto.strip()

    # Comprobamos la condición requerida antes de continuar.
    if not cliente or not proyecto:

        raise ValueError(
            "Debe ingresar el cliente y el proyecto."
        )

    vigencia = validar_numero(
        vigencia, "Vigencia", 1
    )

    # Comprobamos la condición requerida antes de continuar.
    if not vigencia.is_integer():

        raise ValueError(
            "La vigencia debe ser un número entero."
        )

    gastos_generales = validar_numero(
        gastos_generales, "Gastos generales"
    )

    utilidad = validar_numero(
        utilidad, "Utilidad"
    )

    # Si un campo no se proporciona, conservamos su
    # valor anterior mediante COALESCE.

    adicionales = [
        rut_cliente,
        direccion_cliente,
        telefono_cliente,
        correo_cliente,
        consideraciones
    ]

    adicionales = [
        valor.strip() if valor is not None else None
        for valor in adicionales
    ]

    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with obtener_conexion() as conexion:

        conexion.execute("BEGIN IMMEDIATE")

        # Impide modificar cotizaciones emitidas,
        # aprobadas o canceladas.

        verificar_cotizacion_editable(
            conexion, cotizacion_id
        )

        # Actualizamos los registros correspondientes.
        conexion.execute("""
            UPDATE cotizaciones
            SET cliente = ?,
                proyecto = ?,
                vigencia = ?,
                gastos_generales = ?,
                utilidad = ?,
                rut_cliente = COALESCE(?, rut_cliente),
                direccion_cliente = COALESCE(?, direccion_cliente),
                telefono_cliente = COALESCE(?, telefono_cliente),
                correo_cliente = COALESCE(?, correo_cliente),
                consideraciones = COALESCE(?, consideraciones)
            WHERE id = ?
        """, (
            cliente,
            proyecto,
            int(vigencia),
            gastos_generales,
            utilidad,
            *adicionales,
            cotizacion_id
        ))

# ==========================================================
# MODIFICAR CANTIDAD DE UNA PARTIDA
# ==========================================================

def actualizar_partida_cotizacion(
    cotizacion_id,
    detalle_id,
    cantidad
):
    """
    Modifica la cantidad presupuestada sin cambiar el precio
    unitario histórico almacenado.
    """

    cantidad = validar_numero(cantidad, "Cantidad")

    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor que cero.")

    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with obtener_conexion() as conexion:

        conexion.execute("BEGIN IMMEDIATE")

        verificar_cotizacion_editable(
            conexion, cotizacion_id
        )

        cursor = conexion.execute("""
            UPDATE cotizacion_detalle
            SET cantidad = ?
            WHERE id = ?
                AND cotizacion_id = ?
        """, (
            cantidad,
            detalle_id,
            cotizacion_id
        ))

        if cursor.rowcount == 0:
            raise ValueError("La partida no existe en la cotización.")
        from .validaciones import resultado_monetario
        resultado_monetario(_consultar_totales_cotizacion(conexion,cotizacion_id)["total"],"Total cotización")


# ==========================================================
# ELIMINAR PARTIDA DE UNA COTIZACIÓN
# ==========================================================

def eliminar_partida_cotizacion(
    cotizacion_id,
    detalle_id
):
    """
    Elimina una partida de una cotización en elaboración.

    No elimina la partida del maestro ni su APU.
    """

    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with obtener_conexion() as conexion:

        conexion.execute("BEGIN IMMEDIATE")

        verificar_cotizacion_editable(
            conexion, cotizacion_id
        )

        cursor = conexion.execute("""
            DELETE FROM cotizacion_detalle
            WHERE id = ?
                AND cotizacion_id = ?
        """, (
            detalle_id,
            cotizacion_id
        ))

        if cursor.rowcount == 0:
            raise ValueError("La partida no existe en la cotización.")


# ==========================================================
# CONSULTAR COTIZACIONES
# ==========================================================

def obtener_cotizaciones():
    """
    Recupera las cotizaciones junto con los antecedentes
    del cliente y sus consideraciones comerciales.

    Los campos nuevos se agregan al final para mantener
    la compatibilidad con los reportes existentes.
    """

    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with obtener_conexion() as conexion:
        return _consultar_cotizaciones(conexion)


def _consultar_cotizaciones(conexion, cotizacion_id=None):
    return conexion.execute("""
        SELECT
            id,
            cliente,
            proyecto,
            fecha,
            vigencia,
            gastos_generales,
            utilidad,
            iva,
            estado,
            rut_cliente,
            direccion_cliente,
            telefono_cliente,
            correo_cliente,
            consideraciones,
            obra_id
        FROM cotizaciones
        WHERE (? IS NULL OR id = ?)
        ORDER BY id DESC
    """, (cotizacion_id, cotizacion_id)).fetchall()


# ==========================================================
# CONSULTAR PARTIDAS DE UNA COTIZACIÓN
# ==========================================================

def obtener_detalle_cotizacion(cotizacion_id):
    """
    Recupera las partidas y calcula el subtotal individual
    multiplicando la cantidad por el precio unitario.
    """

    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with obtener_conexion() as conexion:
        return _consultar_detalle_cotizacion(conexion, cotizacion_id)


def _consultar_detalle_cotizacion(conexion, cotizacion_id):
    return conexion.execute("""
        SELECT
            id,
            partida_id,
            codigo,
            nombre,
            unidad,
            cantidad,
            precio_unitario,
            cantidad * precio_unitario AS subtotal
        FROM cotizacion_detalle
        WHERE cotizacion_id = ?
        ORDER BY id
    """, (cotizacion_id,)).fetchall()


# ==========================================================
# CÁLCULO ECONÓMICO DE LA COTIZACIÓN
# ==========================================================

def obtener_totales_cotizacion(cotizacion_id):
    """
    Calcula los valores económicos siguiendo la estructura
    del Excel de referencia de SEFEL.

    Los gastos generales y la utilidad se calculan sobre
    el costo directo. El IVA se aplica al total neto.
    """

    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with obtener_conexion() as conexion:
        return _consultar_totales_cotizacion(conexion, cotizacion_id)


def _consultar_totales_cotizacion(conexion, cotizacion_id):
    # Recuperamos el resultado de la consulta.
    datos = conexion.execute("""
        SELECT
            c.gastos_generales,
            c.utilidad,
            c.iva,
            COALESCE(
                SUM(d.cantidad * d.precio_unitario), 0
            )
        FROM cotizaciones c
        LEFT JOIN cotizacion_detalle d
            ON d.cotizacion_id = c.id
        WHERE c.id = ?
        GROUP BY c.id
    """, (cotizacion_id,)).fetchone()

    # Comprobamos la condición requerida antes de continuar.
    if datos is None:
        raise ValueError("La cotización no existe.")

    porcentaje_gg, porcentaje_utilidad, porcentaje_iva, directo = datos

    gastos_generales = directo * porcentaje_gg / 100

    utilidad = directo * porcentaje_utilidad / 100

    neto = directo + gastos_generales + utilidad

    iva = neto * porcentaje_iva / 100

    total = neto + iva

    return {
        "costo_directo": round(directo, 2),
        "gastos_generales": round(gastos_generales, 2),
        "utilidad": round(utilidad, 2),
        "neto": round(neto, 2),
        "iva": round(iva, 2),
        "total": round(total, 2)
    }


def obtener_cotizacion_completa(cotizacion_id):
    """Obtiene encabezado, detalle y totales de la misma lectura SQLite."""
    with obtener_conexion() as conexion:
        conexion.execute("BEGIN")
        encabezados = _consultar_cotizaciones(conexion, cotizacion_id)
        if not encabezados:
            raise ValueError("La cotización no existe.")
        return {
            "cotizacion": encabezados[0],
            "detalles": _consultar_detalle_cotizacion(conexion, cotizacion_id),
            "totales": _consultar_totales_cotizacion(conexion, cotizacion_id),
        }


# ==========================================================
# CAMBIAR ESTADO DE UNA COTIZACIÓN
# ==========================================================

def cambiar_estado_cotizacion(
    cotizacion_id,
    nuevo_estado,
    obra_id=None,
    confirmar_vencida=False
):
    """
    Controla el ciclo de vida de una cotización.

    Cuando se aprueba, vincula la cotización con una obra
    y traspasa sus partidas al presupuesto de ejecución.

    Todas las operaciones se realizan dentro de una misma
    transacción para evitar registros incompletos.
    """

    # Definimos los cambios de estado permitidos.

    transiciones = {
        "En elaboración": ("Emitido", "No aplica"),
        "Emitido": ("Aprobado", "No aplica"),
        "Aprobado": (),
        "No aplica": ()
    }

    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with obtener_conexion() as conexion:

        # Bloqueamos temporalmente otras escrituras para
        # evitar aprobaciones simultáneas o duplicadas.

        conexion.execute("BEGIN IMMEDIATE")

        # Recuperamos el resultado de la consulta.
        fila = conexion.execute("""
            SELECT estado, obra_id, fecha, vigencia
            FROM cotizaciones
            WHERE id = ?
        """, (cotizacion_id,)).fetchone()

        # Comprobamos la condición requerida antes de continuar.
        if fila is None:

            raise ValueError(
                "La cotización no existe."
            )

        estado_actual = fila[0]

        obra_actual = fila[1]
        if nuevo_estado=="Aprobado":
            from datetime import timedelta
            try: vence=date.fromisoformat(fila[2])+timedelta(days=fila[3])
            except (ValueError,TypeError,OverflowError):
                raise ValueError("No se puede verificar la vigencia de la cotización.")
            if date.today()>vence and confirmar_vencida is not True:
                raise ValueError("La cotización está vencida. Confirme expresamente para aprobarla.")


        # Verificamos que el cambio de estado sea válido.

        if nuevo_estado not in transiciones[estado_actual]:

            raise ValueError(
                "El cambio de estado no está permitido."
            )

        # ==================================================
        # EMISIÓN DE LA COTIZACIÓN
        # ==================================================

        if nuevo_estado == "Emitido":

            cantidad_partidas = conexion.execute("""
                SELECT COUNT(*)
                FROM cotizacion_detalle
                WHERE cotizacion_id = ?
            """, (cotizacion_id,)).fetchone()[0]

            if cantidad_partidas == 0:

                raise ValueError(
                    "No se puede emitir una cotización "
                    "sin partidas."
                )

        # ==================================================
        # APROBACIÓN Y TRASPASO AL PRESUPUESTO
        # ==================================================

        if nuevo_estado == "Aprobado":

            # Es obligatorio seleccionar una obra antes
            # de aprobar la cotización.

            if obra_id is None:

                raise ValueError(
                    "Debe seleccionar una obra."
                )

            # Comprobamos la condición requerida antes de continuar.
            if obra_actual is not None:

                raise ValueError(
                    "La cotización ya tiene una obra asociada."
                )

            # Verificamos que la obra exista en el servidor.

            obra = conexion.execute("""
                SELECT id, nombre
                FROM obras
                WHERE id = ?
            """, (obra_id,)).fetchone()

            # Comprobamos la condición requerida antes de continuar.
            if obra is None:

                raise ValueError(
                    "La obra seleccionada no existe."
                )

            # Comprobamos que la cotización no haya sido
            # traspasada anteriormente.

            existente = conexion.execute("""
                SELECT id
                FROM presupuestos
                WHERE cotizacion_id = ?
                LIMIT 1
            """, (cotizacion_id,)).fetchone()

            # Comprobamos la condición requerida antes de continuar.
            if existente is not None:

                raise ValueError(
                    "La cotización ya fue traspasada."
                )

            # Recuperamos las partidas y los precios
            # históricos registrados en la cotización.

            detalles = conexion.execute("""
                SELECT
                    partida_id,
                    codigo,
                    nombre,
                    unidad,
                    cantidad,
                    precio_unitario
                FROM cotizacion_detalle
                WHERE cotizacion_id = ?
            """, (cotizacion_id,)).fetchall()

            # Comprobamos la condición requerida antes de continuar.
            if not detalles:

                raise ValueError(
                    "La cotización no contiene partidas."
                )

            # Traspasamos cada partida al presupuesto
            # de la obra seleccionada.

            for detalle in detalles:

                (
                    partida_id,
                    codigo,
                    nombre,
                    unidad,
                    cantidad,
                    precio_unitario
                ) = detalle

                monto = cantidad * precio_unitario
                from .validaciones import resultado_monetario
                resultado_monetario(monto,"Monto de partida")

                # Comprobamos la condición requerida antes de continuar.
                if not math.isfinite(monto):

                    raise ValueError(
                        "El monto de una partida es inválido."
                    )

                # Insertamos los datos en la base de datos.
                conexion.execute("""
                    INSERT INTO presupuestos (
                        obra_id,
                        partida,
                        monto,
                        partida_id,
                        codigo_partida,
                        unidad,
                        cantidad,
                        precio_unitario,
                        cotizacion_id
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    obra_id,
                    nombre,
                    monto,
                    partida_id,
                    codigo,
                    unidad,
                    cantidad,
                    precio_unitario,
                    cotizacion_id
                ))

            # Una vez traspasadas todas las partidas,
            # vinculamos la cotización con la obra.

            conexion.execute("""
                UPDATE cotizaciones
                SET estado = ?,
                    obra_id = ?
                WHERE id = ?
            """, (
                nuevo_estado,
                obra_id,
                cotizacion_id
            ))

            return True

        # ==================================================
        # OTROS CAMBIOS DE ESTADO
        # ==================================================

        # Emitido y No aplica no generan presupuestos.

        conexion.execute("""
            UPDATE cotizaciones
            SET estado = ?
            WHERE id = ?
        """, (
            nuevo_estado,
            cotizacion_id
        ))

        return True
