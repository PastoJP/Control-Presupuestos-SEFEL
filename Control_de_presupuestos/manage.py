#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


# Encapsula la operación de main dentro de manage para separar esta responsabilidad del resto del flujo.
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
    execute_from_command_line(sys.argv)


# Ejecutamos el programa únicamente cuando se inicia este archivo directamente.
if __name__ == '__main__':
    main()
