import sqlite3
from pathlib import Path

# Localiza la carpeta principal del proyecto.
BASE_DIR = Path(__file__).resolve().parent

# Define las bases de datos que vamos a comparar.
BD_ORIGINAL = BASE_DIR / "sefel.db"
BD_SERVIDOR = BASE_DIR / "servidor.db"

# Tablas necesarias para el funcionamiento del sistema.
TABLAS = [
    "usuarios",
    "obras",
    "recursos",
    "partidas",
    "apu_detalle",
    "presupuestos",
    "gastos"
]


# Verificamos base datos.
# Encapsula la operación de verificar base datos dentro de verificar_bd para separar esta responsabilidad del resto del flujo.
def verificar_base_datos(ruta):
    # Comprueba que exista el archivo antes de conectarse.
    # Esto evita crear accidentalmente una base de datos vacía.
    if not ruta.is_file():
        print(f"No se encontró: {ruta.name}")
        return None

    # Abre la base de datos en modo de solo lectura.
    conexion = sqlite3.connect(
        ruta.as_uri() + "?mode=ro",
        uri=True
    )

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        cursor = conexion.cursor()

        print(f"\nBASE DE DATOS: {ruta.name}")
        print("-" * 45)

        # Comprueba la integridad interna de SQLite.
        cursor.execute("PRAGMA integrity_check")
        integridad = cursor.fetchall()

        print("Integridad:", integridad)

        # Comprueba las relaciones entre tablas.
        cursor.execute("PRAGMA foreign_key_check")
        errores = cursor.fetchall()

        print("Errores de claves foráneas:", len(errores))

        # Obtiene las tablas existentes.
        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """)

        existentes = {
            fila[0] for fila in cursor.fetchall()
        }

        registros = {}

        # Cuenta los registros de cada tabla requerida.
        for tabla in TABLAS:
            if tabla in existentes:
                cursor.execute(
                    f"SELECT COUNT(*) FROM {tabla}"
                )

                cantidad = cursor.fetchone()[0]
                registros[tabla] = cantidad

                print(f"{tabla}: {cantidad} registros")

            else:
                registros[tabla] = None
                print(f"{tabla}: NO EXISTE")

        return {
            "registros": registros,
            "integridad": integridad == [("ok",)],
            "relaciones": len(errores) == 0
        }

    finally:
        # Cierra la conexión al finalizar la comprobación.
        conexion.close()


# Ejecuta la revisión de ambas bases de datos.
original = verificar_base_datos(BD_ORIGINAL)
servidor = verificar_base_datos(BD_SERVIDOR)

print("\nRESULTADO DE LA COMPARACIÓN")
print("-" * 45)

if (
    original is not None
    and servidor is not None
    and original == servidor
    and original["integridad"]
    and original["relaciones"]
    and all(
        cantidad is not None
        for cantidad in original["registros"].values()
    )
):
    print("Comprobación satisfactoria.")
    print("Ambas bases conservan las tablas requeridas")
    print("y la misma cantidad de registros.")
else:
    print("Se detectaron diferencias o problemas.")
    print("Es necesario revisar las bases de datos.")