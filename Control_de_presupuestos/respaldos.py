"""
Sistema de respaldo y recuperación de SEFEL.

Permite crear copias de seguridad de la base centralizada,
verificar su integridad y recuperar información.
"""

import sqlite3
from pathlib import Path
from datetime import datetime
import os

# Ubicación de la base de datos centralizada.
BASE_DIR = Path(__file__).resolve().parent
BASE_DATOS = BASE_DIR / "servidor.db"

# Los respaldos se guardan fuera del repositorio Git.
CARPETA_RESPALDOS = Path.home() / "Respaldos_SEFEL"


# ==========================================================
# VERIFICACIÓN DE INTEGRIDAD
# ==========================================================

def verificar_integridad(ruta):
    """
    Comprueba que la base de datos no esté dañada
    y que sus relaciones sean válidas.
    """

    # Comprobamos la condición requerida antes de continuar.
    if not ruta.is_file():
        return False

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        with sqlite3.connect(
            ruta.as_uri() + "?mode=ro",
            uri=True
        ) as conexion:

            # Recuperamos el resultado de la consulta.
            integridad = conexion.execute(
                "PRAGMA integrity_check"
            ).fetchall()

            # Recuperamos el resultado de la consulta.
            relaciones = conexion.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

            tablas = {
                fila[0] for fila in conexion.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type = 'table'"
                )
            }

            requeridas = {
                "usuarios",
                "obras",
                "recursos",
                "partidas",
                "apu_detalle",
                "presupuestos",
                "gastos",
                "cotizaciones",
                "cotizacion_detalle"
            }

            return (
                integridad == [("ok",)]
                and not relaciones
                and requeridas.issubset(tablas)
            )

    except sqlite3.Error:

        return False


# ==========================================================
# COPIA SEGURA DE SQLITE
# ==========================================================

def copiar_base(origen, destino):
    """
    Utiliza la herramienta de respaldo de SQLite.

    A diferencia de una copia normal de archivos,
    permite obtener una copia consistente de la base.
    """

    with sqlite3.connect(
        origen.as_uri() + "?mode=ro",
        uri=True
    ) as conexion_origen:

        with sqlite3.connect(destino) as conexion_destino:

            conexion_origen.backup(conexion_destino)


# ==========================================================
# CREACIÓN DE RESPALDOS
# ==========================================================

def crear_respaldo():
    """
    Genera un respaldo identificado por fecha y hora.
    """

    # Comprobamos la condición requerida antes de continuar.
    if not BASE_DATOS.is_file():

        raise FileNotFoundError(
            "No se encontró servidor.db."
        )

    CARPETA_RESPALDOS.mkdir(
        parents=True,
        exist_ok=True
    )

    fecha = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    destino = (
        CARPETA_RESPALDOS /
        f"SEFEL_respaldo_{fecha}.db"
    )

    copiar_base(BASE_DATOS, destino)

    # Comprobamos la condición requerida antes de continuar.
    if not verificar_integridad(destino):

        destino.unlink(missing_ok=True)

        raise RuntimeError(
            "El respaldo no superó la verificación."
        )

    print("\nRespaldo creado correctamente.")
    print(f"Ubicación: {destino}")
    print("Integridad: Correcta")

    return destino


# ==========================================================
# RESTAURACIÓN DE RESPALDOS
# ==========================================================

def restaurar_respaldo():
    """
    Recupera una base de datos previamente respaldada.

    Antes de reemplazar la base actual, genera otra
    copia de seguridad para evitar pérdidas.
    """

    archivos = sorted(
        CARPETA_RESPALDOS.glob("*.db"),
        reverse=True
    )

    # Comprobamos la condición requerida antes de continuar.
    if not archivos:

        print("No existen respaldos disponibles.")
        return

    print("\nRESPALDOS DISPONIBLES\n")

    for numero, archivo in enumerate(archivos, 1):

        print(f"{numero}. {archivo.name}")

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        seleccion = int(
            input("\nSeleccione un respaldo: ")
        )

        # Comprobamos la condición requerida antes de continuar.
        if not 1 <= seleccion <= len(archivos):

            print("Selección inválida.")
            return

        respaldo = archivos[seleccion - 1]

    except ValueError:

        print("Debe ingresar un número.")
        return

    # Comprobamos la condición requerida antes de continuar.
    if not verificar_integridad(respaldo):

        print("El respaldo no es válido.")
        return

    print("\nADVERTENCIA:")
    print("Cierre todas las aplicaciones SEFEL.")
    print("Detenga completamente el servidor.")

    confirmacion = input(
        "Escriba RESTAURAR para continuar: "
    )

    if confirmacion != "RESTAURAR":

        print("Operación cancelada.")
        return

    # Evitamos reemplazar una base que conserva
    # archivos auxiliares de transacciones SQLite.

    for extension in ("-wal", "-shm", "-journal"):

        auxiliar = Path(
            str(BASE_DATOS) + extension
        )

        if auxiliar.exists():

            print("Existen archivos de transacciones.")
            print("Compruebe que el servidor esté detenido.")
            return

    # Conservamos la información actual antes
    # de realizar cualquier reemplazo.

    if BASE_DATOS.exists():

        crear_respaldo()

    temporal = BASE_DIR / "restauracion_temporal.db"

    if temporal.exists():

        print("Existe una restauración temporal anterior.")
        return

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:

        copiar_base(respaldo, temporal)

        # Invalidamos las sesiones antiguas para impedir
        # que vuelvan a utilizarse después de restaurar.

        with sqlite3.connect(temporal) as conexion:

            tablas = {
                fila[0] for fila in conexion.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type = 'table'"
                )
            }

            if "sesiones_api" in tablas:

                # Eliminamos los registros correspondientes.
                conexion.execute(
                    "DELETE FROM sesiones_api"
                )

        # Comprobamos la condición requerida antes de continuar.
        if not verificar_integridad(temporal):

            raise RuntimeError(
                "La base restaurada no es válida."
            )

        # Reemplazamos la base únicamente después
        # de comprobar que la copia es correcta.

        os.replace(temporal, BASE_DATOS)

        print("\nBase de datos restaurada correctamente.")
        print("Debe iniciar sesión nuevamente.")

    finally:

        temporal.unlink(missing_ok=True)


# ==========================================================
# MENÚ PRINCIPAL
# ==========================================================

def menu():

    while True:

        print("\n================================")
        print(" RESPALDOS Y RECUPERACIÓN SEFEL")
        print("================================")
        print("1. Crear respaldo")
        print("2. Restaurar respaldo")
        print("3. Verificar base de datos")
        print("4. Salir")

        opcion = input("\nSeleccione una opción: ")

        # Controlamos las excepciones que puedan producirse durante la operación.
        try:

            if opcion == "1":

                crear_respaldo()

            elif opcion == "2":

                restaurar_respaldo()

            elif opcion == "3":

                if verificar_integridad(BASE_DATOS):

                    print("Base de datos íntegra.")

                else:

                    print("Error de integridad.")

            elif opcion == "4":

                break

            else:

                print("Opción inválida.")

        except (OSError, sqlite3.Error, RuntimeError) as error:

            print(f"Error: {error}")


# Ejecutamos el programa únicamente cuando se inicia este archivo directamente.
if __name__ == "__main__":

    menu()
