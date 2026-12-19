"""Diagnóstico de archivos de instalación, sin ejecutar código ni modificar permisos."""
from pathlib import Path
from datetime import datetime

ARCHIVOS_SERVIDOR = (
    "servidor/secretos.py",
    "servidor/__init__.py",
    "servidor/settings.py",
    "servidor/certificados.py",
    "servidor/servir.py",
    "servidor/seguridad.py",
    "servidor/mantenimiento.py",
    "iniciar_servidor.py",
)


class ErrorArchivoInicio(RuntimeError):
    """Un módulo del servidor no está disponible para la cuenta actual."""


def comprobar_archivos_servidor(raiz):
    """Lee los módulos de arranque antes de crear claves o abrir la base.

    La existencia de un archivo no garantiza acceso de lectura. Se verifica
    con una apertura real desde el intérprete que ejecuta esta comprobación.
    No se copian archivos, no se cambian ACL ni se ignoran errores del sistema.
    """
    raiz = Path(raiz)
    for nombre in ARCHIVOS_SERVIDOR:
        ruta = raiz / nombre
        try:
            datos = ruta.read_bytes()
        except PermissionError as error:
            raise ErrorArchivoInicio(
                f"No se puede leer {nombre}: acceso denegado. "
                "Cierre SEFEL y extraiga el ZIP completo en una carpeta nueva de su usuario. "
                "No borre datos, no cambie la protección del sistema. "
                "Si persiste, revise los permisos del archivo y las notificaciones de seguridad."
            ) from error
        except FileNotFoundError as error:
            raise ErrorArchivoInicio(
                f"Falta {nombre}. Extraiga todos los archivos del ZIP en una carpeta nueva."
            ) from error
        except OSError as error:
            raise ErrorArchivoInicio(
                f"No se pudo leer {nombre} (error {error.errno}). Revise la instalación."
            ) from error
        try:
            compile(datos, str(ruta), "exec", dont_inherit=True)
        except (SyntaxError, ValueError) as error:
            raise ErrorArchivoInicio(
                f"El archivo {nombre} no contiene código Python válido. "
                "Use una extracción completa del ZIP revisado."
            ) from error


def registrar_fallo(raiz, etapa, error):
    """Guarda la etapa y los códigos del sistema, sin leer ni registrar claves."""
    detalle = str(error) if isinstance(error, ErrorArchivoInicio) else type(error).__name__
    for campo in ("errno", "winerror"):
        valor = getattr(error, campo, None)
        if isinstance(valor, int):
            detalle += f" | {campo}={valor}"
    try:
        ruta = Path(raiz) / "servidor_inicio.log"
        with ruta.open("a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat(timespec='seconds')} | {etapa} | {detalle}\n")
    except OSError:
        # El mensaje de la interfaz se conserva si tampoco se puede escribir el log.
        pass
