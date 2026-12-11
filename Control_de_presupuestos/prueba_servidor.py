import os
from pathlib import Path
from uuid import uuid4

from sefel.database import (
    obtener_conexion,
    obtener_ruta_base_datos,
    agregar_obra,
    obtener_obras
)

# Identificador único para no confundir la obra de prueba
# con otras obras que ya existan en la base de datos.
nombre = "PRUEBA-SERVIDOR-" + uuid4().hex

# Guarda las cantidades originales de registros.
# Obtiene la carpeta principal configurada en Django.
# Evita utilizar __file__, ya que el archivo de pruebas
# se ejecuta mediante la consola de Django.

from django.conf import settings

ruta_original = Path(settings.BASE_DIR) / "sefel.db"
ruta_servidor = Path(obtener_ruta_base_datos()).resolve()

# Impide ejecutar la prueba sobre la base original.
if ruta_servidor.name != "servidor.db":
    raise RuntimeError("La conexión no corresponde al servidor.")

cantidad_inicial = len(obtener_obras())

# Controlamos las excepciones que puedan producirse durante la operación.
try:
    # Registra una obra utilizando las funciones existentes.
    agregar_obra(nombre, "Prueba de persistencia")

    # Consulta nuevamente los registros.
    # Esta función utiliza una nueva conexión a SQLite.
    obras = obtener_obras()

    guardada = any(obra[1] == nombre for obra in obras)

    # Comprobamos la condición requerida antes de continuar.
    if not guardada:
        raise RuntimeError("La obra no fue almacenada.")

    print("Escritura en servidor: CORRECTA")
    print("Persistencia de datos: CORRECTA")

    # Comprueba que la obra no aparezca en la base original.
    import sqlite3

    conexion = sqlite3.connect(
        ruta_original.as_uri() + "?mode=ro",
        uri=True
    )

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        resultado = conexion.execute(
            "SELECT COUNT(*) FROM obras WHERE nombre = ?",
            (nombre,)
        ).fetchone()[0]

        if resultado != 0:
            raise RuntimeError("Se modificó la base original.")

        print("Separación de bases de datos: CORRECTA")

    finally:
        conexion.close()

finally:
    # Elimina únicamente la obra temporal creada para la prueba.
    conexion = obtener_conexion()

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        conexion.execute(
            "DELETE FROM obras WHERE nombre = ?",
            (nombre,)
        )

        # Confirmamos los cambios de la transacción.
        conexion.commit()

    finally:
        conexion.close()

# Comprueba que la cantidad inicial se haya recuperado.
if len(obtener_obras()) != cantidad_inicial:
    raise RuntimeError("La cantidad de obras ha cambiado.")

print("Limpieza de datos de prueba: CORRECTA")
print("PRUEBAS FINALIZADAS SATISFACTORIAMENTE")