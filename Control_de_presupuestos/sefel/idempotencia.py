"""Comprobantes de escritura vinculados en la misma transacción SQLite.

No se reenvían escrituras automáticamente. Si una respuesta se pierde, una
repetición manual de la misma operación devuelve el resultado ya guardado.
"""
import hashlib
import json
import time
from .validaciones import ErrorValidacion

def preparar(c):
    """Crea la tabla de comprobantes dentro de la conexión que realiza la migración."""
    c.execute("""CREATE TABLE IF NOT EXISTS comprobantes_escritura(
        solicitud_id TEXT PRIMARY KEY, operacion TEXT NOT NULL, huella TEXT NOT NULL,
        resultado TEXT NOT NULL, fecha REAL NOT NULL)""")

def huella(datos):
    """Calcula el resumen SHA-256 de una representación JSON estable para reconocer los mismos datos."""
    return hashlib.sha256(json.dumps(datos,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()).hexdigest()

def recuperar(c,solicitud,operacion,datos):
    """Devuelve el resultado previo de un comprobante idéntico y rechaza su reutilización con otros datos."""
    if solicitud is None:return None
    fila=c.execute("SELECT operacion,huella,resultado FROM comprobantes_escritura WHERE solicitud_id=?",(solicitud,)).fetchone()
    if fila is None:return None
    if fila[:2]!=(operacion,huella(datos)):
        raise ErrorValidacion("El comprobante de guardado no coincide con los datos originales.")
    return json.loads(fila[2])

def registrar(c,solicitud,operacion,datos,resultado):
    """Guarda el resultado en la transacción de negocio, de forma que el registro y su comprobante se confirmen juntos."""
    if solicitud is not None:
        c.execute("INSERT INTO comprobantes_escritura VALUES(?,?,?,?,?)",
                  (solicitud,operacion,huella(datos),json.dumps(resultado,allow_nan=False),time.time()))
    return resultado
