"""Protege los PDF existentes si una exportación falla a mitad del proceso."""
from functools import wraps
import os
from pathlib import Path
import tempfile


def pdf_seguro(generar):
    """Genera y valida el archivo temporal antes de publicarlo."""
    @wraps(generar)
    def protegido(ruta, *args, **kwargs):
        destino = Path(ruta).resolve()
        fd, nombre = tempfile.mkstemp(dir=destino.parent, prefix=".sefel-pdf-", suffix=".pdf")
        os.close(fd)
        temporal = Path(nombre)
        try:
            resultado = generar(str(temporal), *args, **kwargs)
            with temporal.open("rb+") as archivo:
                if archivo.read(5) != b"%PDF-":
                    raise ValueError("No se generó un PDF válido.")
                archivo.seek(max(0, temporal.stat().st_size - 1024))
                if b"%%EOF" not in archivo.read():
                    raise ValueError("El PDF está incompleto.")
                os.fsync(archivo.fileno())
            os.replace(temporal, destino)
            return resultado
        finally:
            temporal.unlink(missing_ok=True)
    return protegido
