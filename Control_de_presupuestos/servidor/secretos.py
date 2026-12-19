"""Secretos de instalación: nunca se incluyen en el repositorio ni en los PDF."""
from pathlib import Path
import os
import secrets
import stat

from sefel import database as db
from sefel.bloqueo_archivos import bloquear


def _comprobar_directorio(ruta):
    """No se aceptan enlaces o puntos de reanálisis como carpeta de secretos."""
    datos = ruta.lstat()
    if (not stat.S_ISDIR(datos.st_mode) or stat.S_ISLNK(datos.st_mode)
            or getattr(datos, "st_file_attributes", 0) & 0x400):
        raise RuntimeError("La carpeta privada debe ser un directorio local normal.")


def _preparar_windows(ruta):
    """Una carpeta solo se utiliza si se comprueban sus permisos efectivos.

    Si una instalación previa quedó incompleta, el directorio existente no se
    considera seguro por el simple hecho de existir. No se cambia ni elimina
    una carpeta existente que pudiera contener claves o respaldos.
    """
    from .permisos_windows import sid_usuario, configurar_acl, verificar_acl

    sid = sid_usuario()
    creada = False
    try:
        try:
            ruta.mkdir(parents=True, exist_ok=False)
            creada = True
        except FileExistsError:
            pass
        _comprobar_directorio(ruta)
        if creada:
            configurar_acl(ruta, sid)
        verificar_acl(ruta, sid)
        if creada and any(ruta.iterdir()):
            raise RuntimeError("La carpeta privada nueva contiene archivos inesperados.")
    except Exception:
        # No se han escrito secretos todavía. Solo se intenta retirar nuestro
        # directorio nuevo y vacío; nunca se borran datos ni carpetas anteriores.
        if creada:
            try:
                ruta.rmdir()
            except OSError:
                pass
        raise


def carpeta_privada():
    """Resuelve la ubicación de las claves y falla si no está protegida."""
    ruta = Path(os.environ.get("SEFEL_PRIVADO") or
                Path(db.obtener_ruta_base_datos()).parent / ".sefel-private").absolute()
    if os.name == "nt":
        _preparar_windows(ruta)
    else:
        ruta.mkdir(mode=0o700, parents=True, exist_ok=True)
        _comprobar_directorio(ruta)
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

