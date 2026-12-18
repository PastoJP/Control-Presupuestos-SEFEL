"""Secretos de instalación: nunca se incluyen en el repositorio ni en los PDF."""
from pathlib import Path
import os
import secrets
import subprocess
import csv

from sefel import database as db
from sefel.bloqueo_archivos import bloquear


def carpeta_privada():
    """La ruta sigue a la base central, incluidas las copias temporales de prueba."""
    ruta = Path(os.environ.get("SEFEL_PRIVADO") or
                Path(db.obtener_ruta_base_datos()).parent / ".sefel-private").resolve()
    nueva = not ruta.exists()
    ruta.mkdir(mode=0o700, parents=True, exist_ok=True)
    if os.name == "nt" and nueva:
        # ACL de la cuenta Windows que instala SEFEL y SYSTEM, sin herencia pública.
        datos = subprocess.check_output(["whoami", "/user", "/fo", "csv", "/nh"],
                                         text=True, encoding="oem")
        sid = next(csv.reader(datos.splitlines()))[1]
        subprocess.run(["icacls", str(ruta), "/inheritance:r", "/grant:r",
                        f"*{sid}:(OI)(CI)F", "*S-1-5-18:(OI)(CI)F"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif os.name != "nt":
        ruta.chmod(0o700)
    return ruta


def escribir_una_vez(nombre, contenido):
    """Crea de forma exclusiva; no rota claves al reiniciar."""
    ruta = carpeta_privada() / nombre
    if ruta.is_file():
        return ruta.read_bytes()
    with bloquear(ruta.parent, "clave-" + nombre):
        if not ruta.exists():
            fd = os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(contenido)
                f.flush()
                os.fsync(f.fileno())
        return ruta.read_bytes()


def clave_django():
    return escribir_una_vez("django.key", secrets.token_urlsafe(64).encode()).decode()


def cifrador(nombre, crear=True):
    # Fernet aporta cifrado autenticado para los respaldos.
    from cryptography.fernet import Fernet
    ruta=carpeta_privada()/nombre
    if not crear and not ruta.is_file():
        raise ValueError("Falta la clave de recuperación de la instalación.")
    return Fernet(escribir_una_vez(nombre, Fernet.generate_key()))

