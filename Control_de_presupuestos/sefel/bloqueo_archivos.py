"""Bloqueos de proceso compartidos por el servidor y la restauración.

Los archivos son marcadores persistentes; el sistema operativo libera el
bloqueo al cerrar el proceso, incluso si este se interrumpe inesperadamente.
No se eliminan los marcadores, para evitar bloquear dos archivos diferentes.
"""
from contextlib import contextmanager
from pathlib import Path
import os

ROLES = ("inicio", "auth", "catalogo", "gestion")


@contextmanager
def bloquear(carpeta, nombre):
    carpeta = Path(carpeta)
    ruta = carpeta / f".sefel-{nombre}.lock"
    with ruta.open("a+b") as archivo:
        # Windows necesita un byte para aplicar el bloqueo de región.
        archivo.seek(0, os.SEEK_END)
        if archivo.tell() == 0:
            archivo.write(b"0")
            archivo.flush()
        archivo.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(archivo.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(archivo.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError(
                "SEFEL está en uso o en mantenimiento. Detenga todos los servicios "
                "y vuelva a intentar."
            ) from exc
        try:
            yield
        finally:
            # Cerrar el archivo libera el bloqueo en ambos sistemas.
            pass
