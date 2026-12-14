import sqlite3
import os
import hashlib
import secrets
import hmac
import math


# ======================================================
# CONFIGURACIÓN DE LA CONEXIÓN A LA BASE DE DATOS
# ======================================================

def obtener_ruta_base_datos():
    """
    Determina qué base de datos debe utilizar el sistema.

    Django utilizará servidor.db y la aplicación original
    continuará utilizando sefel.db durante la transición.
    """

    # Consulta si el servidor ha configurado una ruta
    # mediante una variable de entorno.
    ruta_servidor = os.environ.get("SEFEL_DB_PATH")

    if ruta_servidor:
        return os.path.abspath(ruta_servidor)

    # Si no existe una configuración del servidor,
    # conserva la conexión original de la aplicación.
    return os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "sefel.db"
    )


def base_datos_existe():
    """
    Comprueba que el archivo de base de datos exista.
    """

    # Obtenemos ruta base datos.
    ruta = obtener_ruta_base_datos()

    return os.path.isfile(ruta)


# Recupera conexion para que el módulo que llama pueda utilizar el resultado.
def obtener_conexion():
    """
    Establece una conexión con la base de datos configurada.
    """

    # Obtenemos ruta base datos.
    ruta = obtener_ruta_base_datos()

    # Evita que SQLite cree una base de datos vacía
    # cuando el archivo original no se encuentra.
    if not os.path.isfile(ruta):
        raise FileNotFoundError(
            f"No se encontró la base de datos: {ruta}"
        )

    # Establece un tiempo de espera de 10 segundos
    # cuando otra conexión está utilizando la base de datos.
    conexion = sqlite3.connect(ruta, timeout=10)

    # Activa las restricciones de claves foráneas
    # para mantener la integridad entre las tablas.
    conexion.execute("PRAGMA foreign_keys = ON")

    return conexion


# SEGURIDAD DE USUARIOS

def generar_hash_contrasena(contrasena, salt=None):
    """
    Genera un hash seguro utilizando PBKDF2-HMAC-SHA256.
    Retorna el salt y el hash en formato hexadecimal.
    """

    # Comprobamos la condición requerida antes de continuar.
    if salt is None:
        salt = secrets.token_bytes(16)

    hash_contrasena = hashlib.pbkdf2_hmac(
        "sha256",
        contrasena.encode("utf-8"),
        salt,
        200000
    )

    return salt.hex(), hash_contrasena.hex()


# Encapsula la operación de verificar hash contrasena dentro de database para separar esta responsabilidad del resto del flujo.
def verificar_hash_contrasena(contrasena, salt_hex, hash_guardado):
    """
    Comprueba una contraseña ingresada contra el hash
    almacenado en la base de datos.
    """

    salt = bytes.fromhex(salt_hex)

    _, hash_generado = generar_hash_contrasena(
        contrasena,
        salt
    )

    return hmac.compare_digest(
        hash_generado,
        hash_guardado
    )


# Construye o inicializa usuario; concentra esta tarea para reutilizarla desde el flujo principal.
def crear_usuario(
    usuario,
    contrasena,
    rol="administrador"
):
    """
    Crea un usuario almacenando únicamente el salt,
    el hash de la contraseña y su rol.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    salt, hash_contrasena = generar_hash_contrasena(
        contrasena
    )

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        cursor.execute(
            """
            INSERT INTO usuarios (
                usuario,
                password_hash,
                salt,
                rol
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                usuario,
                hash_contrasena,
                salt,
                rol
            )
        )

        # Confirmamos los cambios de la transacción.
        conexion.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conexion.close()


# Encapsula la operación de verificar usuario dentro de database para separar esta responsabilidad del resto del flujo.
def verificar_usuario(usuario, contrasena):
    """
    Verifica que el usuario exista y que la contraseña
    coincida con el hash almacenado.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Consultamos los registros requeridos.
    cursor.execute(
        """
        SELECT password_hash, salt
        FROM usuarios
        WHERE usuario = ?
        """,
        (usuario,)
    )

    # Recuperamos el resultado de la consulta.
    resultado = cursor.fetchone()

    conexion.close()

    # Comprobamos la condición requerida antes de continuar.
    if resultado is None:
        return False

    hash_guardado, salt = resultado

    return verificar_hash_contrasena(
        contrasena,
        salt,
        hash_guardado
    )

# Obtenemos rol usuario.
# Recupera rol usuario para que el módulo que llama pueda utilizar el resultado.
def obtener_rol_usuario(usuario):

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Consultamos los registros requeridos.
    cursor.execute(
        """
        SELECT rol
        FROM usuarios
        WHERE usuario = ?
        """,
        (usuario,)
    )

    # Recuperamos el resultado de la consulta.
    resultado = cursor.fetchone()

    conexion.close()

    if resultado:
        return resultado[0]

    return None

# Construye o inicializa usuario administrador; concentra esta tarea para reutilizarla desde el flujo principal.
def crear_usuario_administrador():
    """
    Crea el usuario administrador inicial solamente
    si todavía no existe.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Consultamos los registros requeridos.
    cursor.execute(
        """
        SELECT id
        FROM usuarios
        WHERE usuario = ?
        """,
        ("admin",)
    )

    # Recuperamos el resultado de la consulta.
    usuario_existente = cursor.fetchone()

    conexion.close()

    # Comprobamos la condición requerida antes de continuar.
    if usuario_existente is None:
        crear_usuario(
            "admin",
            "123"
        )

# Construye o inicializa usuario gerencia; concentra esta tarea para reutilizarla desde el flujo principal.
def crear_usuario_gerencia():
    """
    Crea el usuario de gerencia solamente
    si todavía no existe.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Consultamos los registros requeridos.
    cursor.execute(
        """
        SELECT id
        FROM usuarios
        WHERE usuario = ?
        """,
        ("gerencia",)
    )

    # Recuperamos el resultado de la consulta.
    usuario_existente = cursor.fetchone()

    conexion.close()

    # Comprobamos la condición requerida antes de continuar.
    if usuario_existente is None:
        crear_usuario(
            "gerencia",
            "123",
            "gerencia"
        )

# CREACIÓN DE BASE DE DATOS

# Construye o inicializa base datos; concentra esta tarea para reutilizarla desde el flujo principal.
def crear_base_datos():
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Creamos la estructura de almacenamiento si corresponde.
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            rol TEXT NOT NULL DEFAULT 'administrador'
        )
        """
    )

    # Configuramos una opción de SQLite.
    cursor.execute(
        "PRAGMA table_info(usuarios)"
    )

    columnas_usuarios = [
        columna[1]
        for columna in cursor.fetchall()
    ]

    # Comprobamos el rol antes de continuar con la operación.
    if "rol" not in columnas_usuarios:
        cursor.execute(
            """
            ALTER TABLE usuarios
            ADD COLUMN rol TEXT NOT NULL
            DEFAULT 'administrador'
            """
        )

    # Creamos la estructura de almacenamiento si corresponde.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS obras (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            descripcion TEXT
        )
    """)

    # Creamos la estructura de almacenamiento si corresponde.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS presupuestos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            obra_id INTEGER NOT NULL,
            partida TEXT NOT NULL,
            monto REAL NOT NULL,
            FOREIGN KEY (obra_id) REFERENCES obras(id)
        )
    """)

    # Creamos la estructura de almacenamiento si corresponde.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gastos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            obra_id INTEGER NOT NULL,
            partida TEXT NOT NULL,
            concepto TEXT NOT NULL,
            monto REAL NOT NULL,
            fecha TEXT NOT NULL,
            FOREIGN KEY (obra_id) REFERENCES obras(id)
        )
    """)


    # MAESTRO DE RECURSOS
    # Crea una tabla en SQLite para almacenar los recursos
    # utilizados en la elaboración de APU y presupuestos.
    # IF NOT EXISTS evita volver a crear la tabla si ya existe,
    # conservando los registros almacenados anteriormente.

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recursos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE COLLATE NOCASE,
            nombre TEXT NOT NULL,
            categoria TEXT NOT NULL CHECK (
                length(trim(categoria)) BETWEEN 1 AND 100
            ),
            unidad TEXT NOT NULL,
            precio_unitario REAL NOT NULL CHECK (
                precio_unitario >= 0
            ),
            activo INTEGER NOT NULL DEFAULT 1 CHECK (
                activo IN (0, 1)
            )
        )
    """)

    # ======================================================
    # MAESTRO DE PARTIDAS
    # ======================================================

    # Crea una tabla para almacenar las actividades
    # constructivas que serán utilizadas en los APU
    # y en la elaboración de presupuestos.
    #
    # IF NOT EXISTS evita crear nuevamente la tabla
    # si ya existe, conservando los datos anteriores.

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS partidas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE COLLATE NOCASE
                CHECK (length(trim(codigo)) > 0),
            nombre TEXT NOT NULL
                CHECK (length(trim(nombre)) > 0),
            descripcion TEXT NOT NULL DEFAULT '',
            unidad TEXT NOT NULL
                CHECK (length(trim(unidad)) > 0),
            activo INTEGER NOT NULL DEFAULT 1 CHECK (
                activo IN (0, 1)
            )
        )
    """)

    # ======================================================
    # ANÁLISIS DE PRECIOS UNITARIOS (APU)
    # ======================================================

    # Esta tabla relaciona las partidas constructivas
    # con los recursos necesarios para ejecutarlas.
    #
    # Permite indicar la cantidad de cada recurso
    # requerido para completar una unidad de partida.
    #
    # IF NOT EXISTS evita volver a crear la tabla
    # si ya existe, conservando los datos almacenados.

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS apu_detalle (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            partida_id INTEGER NOT NULL,

            recurso_id INTEGER NOT NULL,

            cantidad REAL NOT NULL CHECK (
                typeof(cantidad) IN ('real', 'integer')
                AND cantidad > 0
                AND cantidad <= 1.7976931348623157e308
            ),

            UNIQUE (partida_id, recurso_id),

            FOREIGN KEY (partida_id)
                REFERENCES partidas(id)
                ON DELETE RESTRICT,

            FOREIGN KEY (recurso_id)
                REFERENCES recursos(id)
                ON DELETE RESTRICT
        )
    """)

    # ======================================================
    # AMPLIACIÓN DEL MÓDULO DE PRESUPUESTOS
    # ======================================================

    # Consulta la estructura actual de la tabla presupuestos.
    # PRAGMA table_info permite conocer las columnas que
    # existen actualmente en una tabla de SQLite.

    cursor.execute("PRAGMA table_info(presupuestos)")

    # Almacena los nombres de las columnas existentes.
    # Se utiliza esta información para evitar agregar
    # una columna que ya fue creada anteriormente.

    columnas_presupuestos = [
        columna[1]
        for columna in cursor.fetchall()
    ]

    # Relaciona el presupuesto con una partida del catálogo.
    # Los registros anteriores conservarán un valor NULL,
    # ya que fueron ingresados manualmente.

    if "partida_id" not in columnas_presupuestos:
        cursor.execute("""
            ALTER TABLE presupuestos
            ADD COLUMN partida_id INTEGER
            REFERENCES partidas(id)
            ON DELETE RESTRICT
        """)

    # Conserva el código de la partida utilizado
    # al momento de registrar el presupuesto.

    if "codigo_partida" not in columnas_presupuestos:
        cursor.execute("""
            ALTER TABLE presupuestos
            ADD COLUMN codigo_partida TEXT
        """)

    # Almacena la unidad de medida original de la partida.
    # Esto permite conservarla aunque posteriormente
    # se modifique en el maestro de partidas.

    if "unidad" not in columnas_presupuestos:
        cursor.execute("""
            ALTER TABLE presupuestos
            ADD COLUMN unidad TEXT
        """)

    # Almacena la cantidad de obra presupuestada.
    # CHECK impide registrar cantidades negativas,
    # iguales a cero o valores infinitos.
    # NULL permite conservar los registros anteriores.

    if "cantidad" not in columnas_presupuestos:
        cursor.execute("""
            ALTER TABLE presupuestos
            ADD COLUMN cantidad REAL CHECK (
                cantidad IS NULL OR (
                    typeof(cantidad) IN ('real', 'integer')
                    AND cantidad > 0
                    AND cantidad <= 1.7976931348623157e308
                )
            )
        """)

    # Conserva el costo unitario obtenido desde el APU
    # al momento de registrar el presupuesto.
    #
    # Se almacena de forma independiente para evitar
    # que los cambios futuros de precios en Recursos
    # modifiquen los presupuestos ya registrados.

    if "precio_unitario" not in columnas_presupuestos:
        cursor.execute("""
            ALTER TABLE presupuestos
            ADD COLUMN precio_unitario REAL CHECK (
                precio_unitario IS NULL OR (
                    typeof(precio_unitario) IN ('real', 'integer')
                    AND precio_unitario >= 0
                    AND precio_unitario <= 1.7976931348623157e308
                )
            )
        """)

    # Confirmamos los cambios de la transacción.
    conexion.commit()
    conexion.close()

    crear_usuario_administrador()
    crear_usuario_gerencia()


# OBRAS

# Encapsula la operación de agregar obra dentro de database para separar esta responsabilidad del resto del flujo.
def agregar_obra(nombre, descripcion):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Insertamos los datos en la base de datos.
    cursor.execute(
        """
        INSERT INTO obras (nombre, descripcion)
        VALUES (?, ?)
        """,
        (nombre, descripcion)
    )

    identificador = cursor.lastrowid
    conexion.commit()
    conexion.close()
    return identificador


# Obtenemos obras.
# Recupera obras para que el módulo que llama pueda utilizar el resultado.
def obtener_obras():
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Consultamos los registros requeridos.
    cursor.execute(
        """
        SELECT id, nombre, descripcion
        FROM obras
        ORDER BY id DESC
        """
    )

    # Recuperamos el resultado de la consulta.
    obras = cursor.fetchall()

    conexion.close()
    return obras


# PRESUPUESTOS

# Encapsula la operación de agregar presupuesto dentro de database para separar esta responsabilidad del resto del flujo.
def agregar_presupuesto(obra_id, partida, monto):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Insertamos los datos en la base de datos.
    cursor.execute(
        """
        INSERT INTO presupuestos (obra_id, partida, monto)
        VALUES (?, ?, ?)
        """,
        (obra_id, partida, monto)
    )

    # Confirmamos los cambios de la transacción.
    conexion.commit()
    conexion.close()


# Obtenemos presupuestos.
def obtener_presupuestos():
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Consultamos los registros requeridos.
    cursor.execute(
        """
        SELECT
            presupuestos.id,
            obras.nombre,
            presupuestos.partida,
            presupuestos.monto
        FROM presupuestos
        INNER JOIN obras
            ON presupuestos.obra_id = obras.id
        ORDER BY presupuestos.id DESC
        """
    )

    # Recuperamos el resultado de la consulta.
    presupuestos = cursor.fetchall()

    conexion.close()
    return presupuestos


# Obtenemos total presupuesto obra.
def obtener_total_presupuesto_obra(obra_id):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Consultamos los registros requeridos.
    cursor.execute(
        """
        SELECT COALESCE(SUM(monto), 0)
        FROM presupuestos
        WHERE obra_id = ?
        """,
        (obra_id,)
    )

    total = cursor.fetchone()[0]

    conexion.close()
    return total


# GASTOS

# Encapsula la operación de agregar gasto dentro de database para separar esta responsabilidad del resto del flujo.
def agregar_gasto(obra_id, partida, concepto, monto, fecha):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Insertamos los datos en la base de datos.
    cursor.execute(
        """
        INSERT INTO gastos (
            obra_id,
            partida,
            concepto,
            monto,
            fecha
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            obra_id,
            partida,
            concepto,
            monto,
            fecha
        )
    )

    # Confirmamos los cambios de la transacción.
    conexion.commit()
    conexion.close()


# Obtenemos gastos.
def obtener_gastos():
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Consultamos los registros requeridos.
    cursor.execute(
        """
        SELECT
            gastos.id,
            obras.nombre,
            gastos.partida,
            gastos.concepto,
            gastos.monto,
            gastos.fecha
        FROM gastos
        INNER JOIN obras
            ON gastos.obra_id = obras.id
        ORDER BY gastos.id DESC
        """
    )

    # Recuperamos el resultado de la consulta.
    gastos = cursor.fetchall()

    conexion.close()
    return gastos


# Obtenemos total gastos obra.
def obtener_total_gastos_obra(obra_id):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Consultamos los registros requeridos.
    cursor.execute(
        """
        SELECT COALESCE(SUM(monto), 0)
        FROM gastos
        WHERE obra_id = ?
        """,
        (obra_id,)
    )

    total = cursor.fetchone()[0]

    conexion.close()
    return total


# COMPARACIÓN DE COSTOS

# Recupera resumen costos para que el módulo que llama pueda utilizar el resultado.
def obtener_resumen_costos():
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Consultamos los registros requeridos.
    cursor.execute("""
        SELECT
            obras.id,
            obras.nombre,

            COALESCE(
                (
                    SELECT SUM(p.monto)
                    FROM presupuestos p
                    WHERE p.obra_id = obras.id
                ),
                0
            ) AS presupuesto,

            COALESCE(
                (
                    SELECT SUM(g.monto)
                    FROM gastos g
                    WHERE g.obra_id = obras.id
                ),
                0
            ) AS gastos

        FROM obras

        ORDER BY obras.id DESC
    """)

    # Recuperamos el resultado de la consulta.
    datos = cursor.fetchall()

    conexion.close()
    return datos

# Obtenemos resumen partidas obra.
def obtener_resumen_partidas_obra(obra_id):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Consultamos los registros requeridos.
    cursor.execute(
        """
        SELECT
            partidas.partida,

            COALESCE(
                (
                    SELECT SUM(p.monto)
                    FROM presupuestos p
                    WHERE p.obra_id = ?
                    AND p.partida = partidas.partida
                ),
                0
            ) AS presupuesto,

            COALESCE(
                (
                    SELECT SUM(g.monto)
                    FROM gastos g
                    WHERE g.obra_id = ?
                    AND g.partida = partidas.partida
                ),
                0
            ) AS gastos

        FROM (
            SELECT partida
            FROM presupuestos
            WHERE obra_id = ?

            UNION

            SELECT partida
            FROM gastos
            WHERE obra_id = ?
        ) AS partidas

        ORDER BY partidas.partida
        """,
        (
            obra_id,
            obra_id,
            obra_id,
            obra_id
        )
    )

    # Recuperamos el resultado de la consulta.
    datos = cursor.fetchall()

    conexion.close()
    return datos

# Actualizamos gasto.
def actualizar_gasto(
    gasto_id,
    obra_id,
    partida,
    concepto,
    monto,
    fecha
):
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Actualizamos los registros correspondientes.
    cursor.execute(
        """
        UPDATE gastos
        SET
            obra_id = ?,
            partida = ?,
            concepto = ?,
            monto = ?,
            fecha = ?
        WHERE id = ?
        """,
        (
            obra_id,
            partida,
            concepto,
            monto,
            fecha,
            gasto_id
        )
    )

    # Confirmamos los cambios de la transacción.
    conexion.commit()
    conexion.close()


# ==========================================================
# MAESTRO DE RECURSOS
# ==========================================================

# Estas funciones permiten administrar los recursos
# almacenados en la base de datos SQLite.
# Posteriormente serán utilizadas por la interfaz gráfica
# y por el módulo de Análisis de Precios Unitarios (APU).


def agregar_recurso(codigo, nombre, categoria, unidad, precio_unitario):
    """
    Registra un nuevo recurso en la base de datos.

    Recibe el código, nombre, categoría, unidad de medida
    y precio unitario ingresados por el usuario.
    El recurso queda activo de manera predeterminada.
    """

    # Abre una conexión con la base de datos existente.
    conexion = obtener_conexion()

    # El cursor permite ejecutar instrucciones SQL.
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        cursor.execute("BEGIN IMMEDIATE")
        siguiente = cursor.execute("SELECT COALESCE(MAX(id),0)+1 FROM recursos").fetchone()[0]
        codigo = f"REC-{siguiente:06d}"
        while cursor.execute("SELECT 1 FROM recursos WHERE codigo=?", (codigo,)).fetchone():
            siguiente += 1
            codigo = f"REC-{siguiente:06d}"
        # INSERT INTO permite agregar un nuevo registro.
        # Los signos de interrogación representan parámetros.
        # Evitan concatenar directamente los datos ingresados
        # por el usuario y ayudan a prevenir inyecciones SQL.

        cursor.execute("""
            INSERT INTO recursos (
                codigo,
                nombre,
                categoria,
                unidad,
                precio_unitario
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            codigo.strip(),
            nombre.strip(),
            categoria,
            unidad.strip(),
            precio_unitario
        ))

        # Guarda permanentemente los cambios realizados.
        conexion.commit()

        # Devuelve True para indicar un registro exitoso.
        return True

    except sqlite3.IntegrityError:

        # Captura errores relacionados con las restricciones
        # de la tabla, como códigos duplicados o precios negativos.
        conexion.rollback()
        return False

    finally:

        # Cierra la conexión aunque ocurra un error.
        conexion.close()


# Recupera recursos para que el módulo que llama pueda utilizar el resultado.
def obtener_recursos():
    """
    Consulta todos los recursos registrados, incluyendo
    aquellos que se encuentran activos e inactivos.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        # SELECT permite consultar los campos de la tabla.
        # ORDER BY organiza los resultados por nombre.

        cursor.execute("""
            SELECT
                id,
                codigo,
                nombre,
                categoria,
                unidad,
                precio_unitario,
                activo
            FROM recursos
            ORDER BY nombre ASC
        """)

        # fetchall recupera todos los registros encontrados
        # y los devuelve como una lista de tuplas.
        return cursor.fetchall()

    finally:
        conexion.close()


def actualizar_recurso(
    recurso_id,
    codigo,
    nombre,
    categoria,
    unidad,
    precio_unitario
):
    """
    Modifica la información de un recurso existente.

    Utiliza el identificador interno del recurso para
    actualizar únicamente el registro seleccionado.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        # UPDATE modifica los campos de un registro existente.
        # WHERE id = ? evita modificar todos los recursos
        # y limita el cambio al recurso seleccionado.

        cursor.execute("""
            UPDATE recursos
            SET
                codigo = ?,
                nombre = ?,
                categoria = ?,
                unidad = ?,
                precio_unitario = ?
            WHERE id = ?
        """, (
            codigo.strip(),
            nombre.strip(),
            categoria,
            unidad.strip(),
            precio_unitario,
            recurso_id
        ))

        # Confirmamos los cambios de la transacción.
        conexion.commit()

        # rowcount indica cuántos registros fueron modificados.
        # Si no existe el recurso, devuelve False.
        return cursor.rowcount > 0

    except sqlite3.IntegrityError:
        conexion.rollback()
        return False

    finally:
        conexion.close()


# Encapsula la operación de desactivar recurso dentro de database para separar esta responsabilidad del resto del flujo.
def desactivar_recurso(recurso_id):
    """
    Cambia el estado de un recurso de activo a inactivo.

    No elimina el registro de la base de datos, permitiendo
    conservar su información y sus futuras relaciones
    con los APU y presupuestos.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        # El valor 0 representa un recurso inactivo.
        # Se modifica únicamente el campo activo.

        cursor.execute("""
            UPDATE recursos
            SET activo = 0
            WHERE id = ?
        """, (recurso_id,))

        # Confirmamos los cambios de la transacción.
        conexion.commit()

        return cursor.rowcount > 0

    finally:
        conexion.close()


# Encapsula la operación de activar recurso dentro de database para separar esta responsabilidad del resto del flujo.
def activar_recurso(recurso_id):
    """
    Permite volver a habilitar un recurso desactivado
    sin tener que registrarlo nuevamente.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        # El valor 1 representa un recurso activo.

        cursor.execute("""
            UPDATE recursos
            SET activo = 1
            WHERE id = ?
        """, (recurso_id,))

        # Confirmamos los cambios de la transacción.
        conexion.commit()

        return cursor.rowcount > 0

    finally:
        conexion.close()


# Encapsula la operación de buscar recursos dentro de database para separar esta responsabilidad del resto del flujo.
def buscar_recursos(texto):
    """
    Busca recursos utilizando su código, nombre o categoría.

    Permite encontrar coincidencias parciales sin necesidad
    de escribir el nombre completo del recurso.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # strip elimina espacios innecesarios al inicio y al final.
    # El símbolo % permite buscar coincidencias parciales.
    # Por ejemplo, buscar "cem" puede encontrar "Cemento".

    busqueda = f"%{texto.strip()}%"

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        # LIKE compara el texto ingresado con los datos
        # almacenados en los campos seleccionados.
        # OR permite encontrar coincidencias en cualquiera
        # de los tres campos consultados.

        cursor.execute("""
            SELECT
                id,
                codigo,
                nombre,
                categoria,
                unidad,
                precio_unitario,
                activo
            FROM recursos
            WHERE codigo LIKE ?
               OR nombre LIKE ?
               OR categoria LIKE ?
            ORDER BY nombre ASC
        """, (
            busqueda,
            busqueda,
            busqueda
        ))

        return cursor.fetchall()

    finally:
        conexion.close()

# ==========================================================
# MAESTRO DE PARTIDAS
# ==========================================================

# Estas funciones permiten administrar las actividades
# constructivas almacenadas en la base de datos.
# Posteriormente serán utilizadas por la interfaz gráfica,
# el módulo APU y la elaboración de presupuestos.


def agregar_partida(codigo, nombre, descripcion, unidad):
    """
    Registra una nueva partida constructiva.
    La partida queda activa de manera predeterminada.
    """

    # Abre la conexión con la base de datos SQLite.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        cursor.execute("BEGIN IMMEDIATE")
        siguiente = cursor.execute("SELECT COALESCE(MAX(id),0)+1 FROM partidas").fetchone()[0]
        codigo = f"PAR-{siguiente:06d}"
        while cursor.execute("SELECT 1 FROM partidas WHERE codigo=?", (codigo,)).fetchone():
            siguiente += 1
            codigo = f"PAR-{siguiente:06d}"
        # INSERT INTO agrega un nuevo registro.
        # Los parámetros ? ayudan a prevenir inyecciones SQL
        # al separar los datos de las instrucciones SQL.
        cursor.execute("""
            INSERT INTO partidas (
                codigo,
                nombre,
                descripcion,
                unidad
            )
            VALUES (?, ?, ?, ?)
        """, (
            codigo.strip().upper(),
            nombre.strip(),
            descripcion.strip(),
            unidad.strip()
        ))

        # Guarda los cambios permanentemente.
        conexion.commit()

        return True

    except sqlite3.IntegrityError:

        # Controla errores de integridad, como códigos
        # duplicados o campos obligatorios vacíos.
        conexion.rollback()
        return False

    finally:

        # Cierra la conexión incluso si ocurre un error.
        conexion.close()


# Recupera partidas para que el módulo que llama pueda utilizar el resultado.
def obtener_partidas():
    """
    Consulta todas las partidas registradas,
    incluyendo las activas e inactivas.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        # SELECT recupera los campos de la tabla.
        # ORDER BY organiza las partidas alfabéticamente.
        cursor.execute("""
            SELECT
                id,
                codigo,
                nombre,
                descripcion,
                unidad,
                activo
            FROM partidas
            ORDER BY nombre ASC
        """)

        # Devuelve los registros como una lista de tuplas.
        return cursor.fetchall()

    finally:
        conexion.close()


# Encapsula la operación de actualizar partida dentro de database para separar esta responsabilidad del resto del flujo.
def actualizar_partida(
    partida_id,
    codigo,
    nombre,
    descripcion,
    unidad
):
    """
    Modifica los datos de una partida existente
    utilizando su identificador interno.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        # UPDATE modifica la información almacenada.
        # WHERE id = ? limita la modificación a la
        # partida seleccionada por el usuario.
        cursor.execute("""
            UPDATE partidas
            SET
                codigo = ?,
                nombre = ?,
                descripcion = ?,
                unidad = ?
            WHERE id = ?
        """, (
            codigo.strip().upper(),
            nombre.strip(),
            descripcion.strip(),
            unidad.strip(),
            partida_id
        ))

        # Confirmamos los cambios de la transacción.
        conexion.commit()

        # Comprueba que exista un registro afectado
        # por la operación de actualización.
        return cursor.rowcount > 0

    except sqlite3.IntegrityError:
        conexion.rollback()
        return False

    finally:
        conexion.close()


# Encapsula la operación de desactivar partida dentro de database para separar esta responsabilidad del resto del flujo.
def desactivar_partida(partida_id):
    """
    Deshabilita una partida sin eliminarla
    permanentemente de la base de datos.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        # El valor 0 representa una partida inactiva.
        # Se conserva el registro para mantener sus
        # futuras relaciones con APU y presupuestos.
        cursor.execute("""
            UPDATE partidas
            SET activo = 0
            WHERE id = ?
        """, (partida_id,))

        # Confirmamos los cambios de la transacción.
        conexion.commit()

        return cursor.rowcount > 0

    finally:
        conexion.close()


# Encapsula la operación de activar partida dentro de database para separar esta responsabilidad del resto del flujo.
def activar_partida(partida_id):
    """
    Reactiva una partida previamente deshabilitada,
    evitando tener que registrarla nuevamente.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        # El valor 1 representa una partida activa.
        cursor.execute("""
            UPDATE partidas
            SET activo = 1
            WHERE id = ?
        """, (partida_id,))

        # Confirmamos los cambios de la transacción.
        conexion.commit()

        return cursor.rowcount > 0

    finally:
        conexion.close()


# Encapsula la operación de buscar partidas dentro de database para separar esta responsabilidad del resto del flujo.
def buscar_partidas(texto):
    """
    Busca partidas mediante su código, nombre
    o descripción.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # El símbolo % permite encontrar coincidencias
    # parciales sin escribir el nombre completo.
    busqueda = f"%{texto.strip()}%"

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        # LIKE permite comparar el texto ingresado.
        # OR busca coincidencias en cualquiera de
        # los tres campos definidos.
        cursor.execute("""
            SELECT
                id,
                codigo,
                nombre,
                descripcion,
                unidad,
                activo
            FROM partidas
            WHERE codigo LIKE ?
               OR nombre LIKE ?
               OR descripcion LIKE ?
            ORDER BY nombre ASC
        """, (
            busqueda,
            busqueda,
            busqueda
        ))

        return cursor.fetchall()

    finally:
        conexion.close()

# ==========================================================
# ANÁLISIS DE PRECIOS UNITARIOS (APU)
# ==========================================================

# Estas funciones permiten relacionar las partidas
# constructivas con los recursos necesarios para ejecutarlas.
#
# También permiten calcular automáticamente el costo
# unitario de cada partida utilizando los precios
# registrados en el maestro de recursos.


def obtener_partidas_activas():
    """
    Consulta únicamente las partidas que se encuentran
    activas y disponibles para elaborar un APU.
    """

    # Abre una conexión con la base de datos SQLite.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        # SELECT recupera los datos necesarios para
        # identificar cada partida en la interfaz gráfica.
        #
        # WHERE activo = 1 excluye las partidas desactivadas.
        #
        # ORDER BY organiza los resultados alfabéticamente.

        cursor.execute("""
            SELECT
                id,
                codigo,
                nombre,
                unidad
            FROM partidas
            WHERE activo = 1
            ORDER BY nombre ASC
        """)

        # Devuelve todas las partidas encontradas
        # mediante una lista de tuplas.

        return cursor.fetchall()

    finally:

        # Cierra la conexión incluso si ocurre un error.

        conexion.close()


# Recupera recursos activos para que el módulo que llama pueda utilizar el resultado.
def obtener_recursos_activos():
    """
    Consulta los recursos activos que pueden incorporarse
    en el análisis de precios unitarios de una partida.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        # Recupera la información necesaria para identificar
        # el recurso y calcular su costo dentro del APU.
        #
        # El precio unitario se obtiene directamente del
        # maestro de recursos para evitar duplicar datos.
        #
        # WHERE activo = 1 impide mostrar recursos
        # desactivados entre las opciones disponibles.

        cursor.execute("""
            SELECT
                id,
                codigo,
                nombre,
                categoria,
                unidad,
                precio_unitario
            FROM recursos
            WHERE activo = 1
            ORDER BY nombre ASC
        """)

        return cursor.fetchall()

    finally:

        conexion.close()

# Encapsula la operación de agregar recurso apu dentro de database para separar esta responsabilidad del resto del flujo.
def agregar_recurso_apu(partida_id, recurso_id, cantidad):
    """
    Asocia un recurso activo a una partida activa,
    indicando la cantidad necesaria para ejecutar
    una unidad de dicha partida.
    """

    # Convierte la cantidad ingresada a un número decimal.
    # Esto permite utilizar cantidades como 0.5, 1.25 o 7.

    try:
        cantidad = float(cantidad)

    except (ValueError, TypeError, OverflowError):
        return False

    # Comprueba que la cantidad sea mayor que cero
    # y que corresponda a un número finito.

    if not math.isfinite(cantidad) or cantidad <= 0:
        return False

    # Abre la conexión con la base de datos SQLite.

    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        # INSERT INTO registra la relación entre
        # una partida y un recurso.
        #
        # SELECT obtiene los identificadores desde
        # sus respectivas tablas.
        #
        # WHERE comprueba que ambos registros existan
        # y se encuentren activos antes de asociarlos.
        #
        # Los parámetros ? evitan concatenar directamente
        # los datos dentro de la instrucción SQL.

        cursor.execute("""
            INSERT INTO apu_detalle (
                partida_id,
                recurso_id,
                cantidad
            )
            SELECT p.id, r.id, ?
            FROM partidas p
            CROSS JOIN recursos r
            WHERE p.id = ?
              AND r.id = ?
              AND p.activo = 1
              AND r.activo = 1
        """, (
            cantidad,
            partida_id,
            recurso_id
        ))

        # Guarda los cambios realizados.

        conexion.commit()

        # Devuelve True si se agregó un registro.
        # Si la partida o el recurso están inactivos
        # o no existen, devuelve False.

        return cursor.rowcount > 0

    except sqlite3.IntegrityError:

        # Controla errores de integridad, como intentar
        # agregar dos veces el mismo recurso a una partida.

        conexion.rollback()
        return False

    finally:

        # Cierra la conexión incluso si ocurre un error.

        conexion.close()

# Encapsula la operación de actualizar cantidad apu dentro de database para separar esta responsabilidad del resto del flujo.
def actualizar_cantidad_apu(detalle_id, cantidad):
    """
    Modifica la cantidad de un recurso que ya se
    encuentra asociado a una partida.
    """

    # Convierte la cantidad a un número decimal
    # y controla posibles errores de conversión.

    try:
        cantidad = float(cantidad)

    except (ValueError, TypeError, OverflowError):
        return False

    # Rechaza cantidades negativas, iguales a cero
    # o que no correspondan a números finitos.

    if not math.isfinite(cantidad) or cantidad <= 0:
        return False

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        # UPDATE modifica únicamente la cantidad
        # del registro seleccionado.
        #
        # WHERE id = ? evita modificar los demás
        # recursos asociados al APU.
        #
        # EXISTS comprueba que la partida y el recurso
        # relacionados continúen activos.

        cursor.execute("""
            UPDATE apu_detalle
            SET cantidad = ?
            WHERE id = ?

            AND EXISTS (
                SELECT 1
                FROM partidas
                WHERE partidas.id = apu_detalle.partida_id
                  AND partidas.activo = 1
            )

            AND EXISTS (
                SELECT 1
                FROM recursos
                WHERE recursos.id = apu_detalle.recurso_id
                  AND recursos.activo = 1
            )
        """, (
            cantidad,
            detalle_id
        ))

        # Guarda la nueva cantidad en SQLite.

        conexion.commit()

        # Comprueba que se haya actualizado un registro.

        return cursor.rowcount > 0

    except sqlite3.IntegrityError:

        # Revertimos los cambios de la transacción.
        conexion.rollback()
        return False

    finally:

        conexion.close()

# Encapsula la operación de eliminar recurso apu dentro de database para separar esta responsabilidad del resto del flujo.
def eliminar_recurso_apu(detalle_id):
    """
    Elimina la asociación entre un recurso y una partida,
    sin eliminar los registros de sus respectivos catálogos.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        # DELETE FROM elimina un registro de apu_detalle.
        #
        # WHERE id = ? limita la eliminación al recurso
        # asociado que fue seleccionado.
        #
        # Esta operación no elimina el recurso del maestro
        # de recursos ni la partida del maestro de partidas.

        cursor.execute("""
            DELETE FROM apu_detalle
            WHERE id = ?
        """, (detalle_id,))

        # Guarda permanentemente la eliminación
        # de la asociación.

        conexion.commit()

        # Devuelve True si se eliminó un registro.
        # Devuelve False si el identificador no existe.

        return cursor.rowcount > 0

    except sqlite3.IntegrityError:

        # Revertimos los cambios de la transacción.
        conexion.rollback()
        return False

    finally:

        conexion.close()

# Recupera detalle apu para que el módulo que llama pueda utilizar el resultado.
def obtener_detalle_apu(partida_id):
    """
    Consulta todos los recursos asociados a una partida,
    incluyendo sus cantidades, precios y subtotales.
    """

    # Abre una conexión con la base de datos SQLite.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        # INNER JOIN relaciona la tabla apu_detalle
        # con el maestro de recursos mediante recurso_id.
        #
        # Esto permite recuperar el nombre, código,
        # categoría, unidad y precio de cada recurso
        # sin duplicar información en la tabla del APU.
        #
        # El subtotal se calcula multiplicando la
        # cantidad requerida por el precio unitario.
        #
        # WHERE limita la consulta a la partida seleccionada.

        cursor.execute("""
            SELECT
                a.id,
                r.id,
                r.codigo,
                r.nombre,
                r.categoria,
                r.unidad,
                a.cantidad,
                r.precio_unitario,
                a.cantidad * r.precio_unitario AS subtotal,
                r.activo
            FROM apu_detalle a
            INNER JOIN recursos r
                ON a.recurso_id = r.id
            WHERE a.partida_id = ?
            ORDER BY r.nombre ASC
        """, (partida_id,))

        # Devuelve todos los recursos asociados
        # mediante una lista de tuplas.
        #
        # Estos datos serán utilizados posteriormente
        # para completar la tabla de la interfaz gráfica.

        return cursor.fetchall()

    finally:

        # Cierra la conexión incluso si ocurre un error.

        conexion.close()

# Recupera total apu para que el módulo que llama pueda utilizar el resultado.
def obtener_total_apu(partida_id):
    """
    Calcula el costo unitario directo de una partida
    sumando los subtotales de sus recursos asociados.
    """

    # Abrimos la conexión con la base de datos.
    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        # SUM permite sumar los subtotales calculados
        # para todos los recursos de la partida.
        #
        # Cada subtotal corresponde a la multiplicación
        # de la cantidad por el precio unitario.
        #
        # COALESCE devuelve cero cuando la partida
        # todavía no tiene recursos asociados.
        #
        # INNER JOIN permite obtener los precios
        # directamente desde el maestro de recursos.

        cursor.execute("""
            SELECT COALESCE(
                SUM(a.cantidad * r.precio_unitario),
                0
            )
            FROM apu_detalle a
            INNER JOIN recursos r
                ON a.recurso_id = r.id
            WHERE a.partida_id = ?
        """, (partida_id,))

        # fetchone recupera el resultado de la consulta.
        # La posición [0] obtiene el valor numérico
        # correspondiente al costo total calculado.

        total = cursor.fetchone()[0]

        return total

    finally:

        # Libera la conexión con la base de datos.

        conexion.close()

# ======================================================
# GESTIÓN DE PRESUPUESTOS MEDIANTE APU
# ======================================================

def obtener_partidas_presupuestables():

    # Establece una conexión con SQLite para consultar
    # las partidas y sus recursos asociados.

    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        # Consulta las partidas activas que poseen
        # recursos asociados mediante la tabla apu_detalle.
        #
        # INNER JOIN permite relacionar las partidas
        # con sus recursos utilizando los identificadores.
        #
        # SUM calcula el costo unitario directo sumando
        # los subtotales de todos los recursos asociados.

        cursor.execute("""
            SELECT
                p.id,
                p.codigo,
                p.nombre,
                p.unidad,
                SUM(a.cantidad * r.precio_unitario)
                    AS costo_unitario

            FROM partidas p

            INNER JOIN apu_detalle a
                ON p.id = a.partida_id

            INNER JOIN recursos r
                ON a.recurso_id = r.id

            WHERE p.activo = 1

            GROUP BY
                p.id,
                p.codigo,
                p.nombre,
                p.unidad

            HAVING MIN(r.activo) = 1

            ORDER BY p.nombre ASC
        """)

        # Recupera los resultados de la consulta.
        #
        # Cada registro contiene el identificador,
        # código, nombre, unidad y costo unitario
        # de una partida disponible.

        partidas = cursor.fetchall()

        # Almacena únicamente las partidas cuyo costo
        # corresponde a un número finito y no negativo.
        #
        # Esto evita utilizar resultados inválidos
        # en los cálculos de presupuestos.

        partidas_validas = []

        for partida in partidas:

            costo_unitario = partida[4]

            # Comprobamos la condición requerida antes de continuar.
            if (
                costo_unitario is not None
                and math.isfinite(costo_unitario)
                and costo_unitario >= 0
            ):
                partidas_validas.append(partida)

        return partidas_validas

    finally:

        # Cierra la conexión incluso si ocurre un error,
        # evitando mantener recursos de SQLite abiertos.

        conexion.close()

# ======================================================
# REGISTRO DE PRESUPUESTOS MEDIANTE APU
# ======================================================

def agregar_presupuesto_apu(obra_id, partida_id, cantidad):

    # Convierte la cantidad recibida en un número decimal.
    # Esto permite presupuestar cantidades enteras
    # y cantidades fraccionarias, como 2.5 m3.

    try:

        cantidad = float(cantidad)

    except (ValueError, TypeError, OverflowError):

        return False

    # Comprueba que la cantidad sea positiva y finita.
    # Evita registrar cantidades negativas, cero,
    # valores infinitos o valores indefinidos.

    if not math.isfinite(cantidad) or cantidad <= 0:

        return False

    # Establece una conexión con la base de datos.

    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        # Inicia una transacción de escritura.
        # Esto evita que otra conexión modifique los
        # precios mientras calculamos y guardamos
        # el presupuesto.

        cursor.execute("BEGIN IMMEDIATE")

        # Comprueba que la obra seleccionada exista
        # antes de registrar un presupuesto asociado.

        cursor.execute("""
            SELECT id
            FROM obras
            WHERE id = ?
        """, (obra_id,))

        # Comprobamos la condición requerida antes de continuar.
        if cursor.fetchone() is None:

            # Revertimos los cambios de la transacción.
            conexion.rollback()
            return False

        # Recupera los datos de la partida y calcula
        # su costo unitario utilizando los precios
        # vigentes del maestro de recursos.
        #
        # Solo permite partidas activas que tengan
        # recursos asociados y que todos estén activos.

        cursor.execute("""
            SELECT
                p.codigo,
                p.nombre,
                p.unidad,
                SUM(a.cantidad * r.precio_unitario)

            FROM partidas p

            INNER JOIN apu_detalle a
                ON p.id = a.partida_id

            INNER JOIN recursos r
                ON a.recurso_id = r.id

            WHERE p.id = ?
                AND p.activo = 1

            GROUP BY
                p.id,
                p.codigo,
                p.nombre,
                p.unidad

            HAVING MIN(r.activo) = 1

        """, (partida_id,))

        # Recuperamos el resultado de la consulta.
        partida = cursor.fetchone()

        # Si no existe una partida válida, cancela
        # la operación sin modificar la base de datos.

        if partida is None:

            # Revertimos los cambios de la transacción.
            conexion.rollback()
            return False

        # Separa los datos recuperados de la consulta
        # para utilizarlos durante el registro.

        codigo = partida[0]
        nombre = partida[1]
        unidad = partida[2]
        precio_unitario = partida[3]

        # Verifica que el costo unitario obtenido
        # desde el APU sea válido.

        if (
            precio_unitario is None
            or not math.isfinite(precio_unitario)
            or precio_unitario < 0
        ):

            # Revertimos los cambios de la transacción.
            conexion.rollback()
            return False

        # Calcula automáticamente el monto total
        # de la partida presupuestada.

        monto = cantidad * precio_unitario

        # Comprueba que el resultado de la multiplicación
        # sea válido y no produzca un valor infinito.

        if not math.isfinite(monto):

            # Revertimos los cambios de la transacción.
            conexion.rollback()
            return False

        # Registra el presupuesto conservando los
        # campos originales y los nuevos campos.
        #
        # El nombre y monto mantienen la compatibilidad
        # con Gastos y Comparar costos.
        #
        # El precio unitario se guarda como un valor
        # histórico independiente del precio actual
        # del maestro de recursos.

        cursor.execute("""
            INSERT INTO presupuestos (
                obra_id,
                partida,
                monto,
                partida_id,
                codigo_partida,
                unidad,
                cantidad,
                precio_unitario
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?)

        """, (
            obra_id,
            nombre,
            monto,
            partida_id,
            codigo,
            unidad,
            cantidad,
            precio_unitario
        ))

        # Confirma los cambios realizados en SQLite
        # y devuelve True para indicar que el
        # presupuesto fue registrado correctamente.

        conexion.commit()

        return True

    except sqlite3.IntegrityError:

        # Cancela la operación si se incumple alguna
        # restricción de integridad de la base de datos.

        conexion.rollback()

        return False

    finally:

        # Cierra la conexión al finalizar la operación,
        # independientemente de su resultado.

        conexion.close()

# ======================================================
# CONSULTA DE PRESUPUESTOS DETALLADOS
# ======================================================

def obtener_presupuestos_detallados(obra_id=None):

    # Establece una conexión con SQLite para consultar
    # los presupuestos almacenados en la base de datos.

    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        # Define la consulta principal de presupuestos.
        #
        # INNER JOIN permite obtener el nombre de la obra
        # utilizando el identificador almacenado en
        # la tabla presupuestos.
        #
        # También recuperamos los nuevos campos asociados
        # al APU, incluyendo el precio unitario histórico.

        consulta = """
            SELECT
                p.id,
                p.obra_id,
                o.nombre,
                p.partida_id,
                p.codigo_partida,
                p.partida,
                p.unidad,
                p.cantidad,
                p.precio_unitario,
                p.monto

            FROM presupuestos p

            INNER JOIN obras o
                ON p.obra_id = o.id
        """

        # Si se proporciona el identificador de una obra,
        # la consulta devuelve únicamente los presupuestos
        # asociados a esa obra.
        #
        # Si no se proporciona un identificador, devuelve
        # todos los presupuestos registrados.

        if obra_id is not None:

            consulta += """
                WHERE p.obra_id = ?
                ORDER BY p.id DESC
            """

            cursor.execute(consulta, (obra_id,))

        else:

            consulta += """
                ORDER BY p.id DESC
            """

            cursor.execute(consulta)

        # Recupera todos los registros encontrados.
        #
        # Los presupuestos antiguos conservarán None
        # en los campos que no existían anteriormente.
        #
        # Los presupuestos nuevos incluirán los datos
        # completos de la partida y su costo histórico.

        return cursor.fetchall()

    finally:

        # Cierra la conexión al finalizar la consulta,
        # incluso si ocurre un error durante su ejecución.

        conexion.close()

# ======================================================
# CÁLCULO DEL TOTAL PRESUPUESTADO POR OBRA
# ======================================================

def obtener_total_presupuesto_obra(obra_id):

    # Establece una conexión con SQLite para consultar
    # los presupuestos asociados a una obra determinada.

    conexion = obtener_conexion()
    cursor = conexion.cursor()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        # SUM permite sumar todos los montos almacenados
        # en la tabla presupuestos.
        #
        # WHERE limita la consulta a la obra seleccionada,
        # evitando sumar presupuestos de otras obras.
        #
        # COALESCE devuelve cero cuando la obra todavía
        # no tiene presupuestos registrados.
        #
        # Utilizamos el campo monto porque contiene
        # tanto los presupuestos anteriores como los
        # nuevos presupuestos generados mediante APU.

        cursor.execute("""
            SELECT COALESCE(SUM(monto), 0)
            FROM presupuestos
            WHERE obra_id = ?
        """, (obra_id,))

        # Recupera el resultado de la consulta.
        # fetchone obtiene una fila y [0] recupera
        # el valor total calculado por SQLite.

        total = cursor.fetchone()[0]

        # Devuelve el monto total para utilizarlo
        # posteriormente en la interfaz gráfica.

        return total

    finally:

        # Cierra la conexión al finalizar la consulta,
        # incluso si ocurre un error.

        conexion.close()