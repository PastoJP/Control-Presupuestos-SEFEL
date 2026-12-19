"""Arranque local mínimo de SEFEL 3.1.6.

Los ejecutables llaman a este archivo directamente con el intérprete instalado.
No se abre el selector ni se modifica
la seguridad del servidor. La base y las claves siguen en el proyecto.
"""
import argparse
import os
from pathlib import Path
import sys

from comprobacion_archivos import comprobar_archivos_servidor, ErrorArchivoInicio, registrar_fallo
from conexion_inicio import esperar_conexion

ROOT = Path(__file__).resolve().parent


def configurar_local(raiz):
    """Configura HTTPS en este equipo antes de importar el código de SEFEL."""
    os.environ.update(
        SEFEL_DB_PATH=str(raiz / "servidor.db"),
        SEFEL_PRIVADO=str(raiz / ".sefel-private"),
        SEFEL_TLS="1",
        SEFEL_HOST="127.0.0.1",
        SEFEL_HOSTS="localhost,127.0.0.1",
        SEFEL_BIND="127.0.0.1",
        SEFEL_CERTIFICADO=str(raiz / "certificado_SEFEL.pem"),
    )
    # No se usa el marcador del antiguo panel. Ctrl+C cierra el supervisor.
    os.environ.pop("SEFEL_STOP_FILE", None)


def ejecutar_servidor(raiz):
    """Arranca directamente el supervisor existente en esta misma consola."""
    print("SEFEL | Servidor local", flush=True)
    print("Mantenga esta ventana abierta. Ctrl+C para detener los servicios.", flush=True)
    comprobar_archivos_servidor(raiz)
    from iniciar_servidor import main
    main()
    return 0


def ejecutar_cliente(raiz):
    """Comprueba los tres servicios HTTPS antes de abrir la pantalla de acceso."""
    print("SEFEL | Comprobando servidor local...", flush=True)
    print("Si no lo ha abierto, ejecute primero Servidor.exe.", flush=True)
    if not esperar_conexion("127.0.0.1", raiz / "certificado_SEFEL.pem", plazo=30):
        print("No se verificaron los tres servicios HTTPS. "
              "Revise la consola de Servidor.exe y servidor_inicio.log.", file=sys.stderr, flush=True)
        return 1
    # El cliente permanece en esta llamada, sin crear un proceso Python extra.
    # Importar después de configurar TLS es esencial: configuracion.py lee
    # las variables de entorno cuando se importa.
    from app import main
    print("Conexion verificada. Abriendo inicio de sesion.", flush=True)
    main()
    return 0


def main(argumentos=None):
    parser = argparse.ArgumentParser(description="Inicio local de SEFEL")
    parser.add_argument("modo", choices=("servidor", "cliente"))
    modo = parser.parse_args(argumentos).modo
    configurar_local(ROOT)
    try:
        if modo == "servidor":
            return ejecutar_servidor(ROOT)
        return ejecutar_cliente(ROOT)
    except KeyboardInterrupt:
        print("\nSEFEL detenido.", flush=True)
        return 0
    except (OSError, RuntimeError, ImportError, ValueError) as error:
        if modo == "servidor":
            registrar_fallo(ROOT, "Arranque local", error)
        if isinstance(error, ErrorArchivoInicio):
            detalle = str(error)
        elif isinstance(error, PermissionError):
            nombre = Path(error.filename).name if error.filename else "archivo o carpeta"
            detalle = f"Acceso denegado a {nombre}. Revise los permisos y las notificaciones de seguridad."
        elif isinstance(error, ImportError):
            detalle = f"Falta una importacion ({getattr(error, 'name', None) or 'modulo'}). Revise instalacion.log."
        else:
            detalle = f"Error de inicio ({type(error).__name__}). Revise los registros."
        print(detalle, file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
