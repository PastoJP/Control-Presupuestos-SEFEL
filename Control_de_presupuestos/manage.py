#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'servidor.settings')
    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    if len(sys.argv) > 1 and sys.argv[1] == "runserver":
        from pathlib import Path
        from sefel.bloqueo_archivos import bloquear, ROLES
        servicio = os.environ.get("SEFEL_SERVICIO", "auth")
        if servicio not in ROLES[1:]:
            sys.exit("Servicio SEFEL desconocido.")
        try:
            # Sin autorecarga: el proceso que bloquea debe ser el que atiende.
            if "--noreload" not in sys.argv:
                sys.argv.append("--noreload")
            with bloquear(Path(__file__).resolve().parent, servicio):
                execute_from_command_line(sys.argv)
        except RuntimeError as error:
            sys.exit(str(error))
    else:
        execute_from_command_line(sys.argv)


# Ejecutamos el programa únicamente cuando se inicia este archivo directamente.
if __name__ == '__main__':
    main()
