"""
Verificación de disponibilidad de los servicios SEFEL.

Este archivo comprueba que los tres servicios Django
respondan antes de abrir la aplicación de escritorio.
"""

import os
import time
import sys
import urllib.request

# Dirección del servidor configurada por los archivos BAT.
HOST = os.environ.get("SEFEL_HOST", "127.0.0.1")

# Puertos correspondientes a los tres servicios.
SERVICIOS = {
    "Autenticación": 8000,
    "Catálogo": 8001,
    "Gestión": 8002
}


# Encapsula la operación de verificar servicio dentro de verificar_servicios para separar esta responsabilidad del resto del flujo.
def verificar_servicio(puerto):
    """
    Comprueba si el servicio responde correctamente
    mediante una solicitud HTTP.
    """

    url = f"http://{HOST}:{puerto}/api/estado/"

    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        with urllib.request.urlopen(url, timeout=2) as respuesta:
            return respuesta.status == 200

    except (OSError, ValueError):
        return False


# Encapsula la operación de esperar servicios dentro de verificar_servicios para separar esta responsabilidad del resto del flujo.
def esperar_servicios():
    """
    Espera hasta 30 segundos aproximadamente para
    permitir que los servicios terminen de iniciar.
    """

    limite = time.monotonic() + 30

    pendientes = SERVICIOS.copy()

    while pendientes and time.monotonic() < limite:

        for nombre, puerto in list(pendientes.items()):

            if verificar_servicio(puerto):

                print(f"[OK] {nombre} - Puerto {puerto}")

                del pendientes[nombre]

        if pendientes:
            time.sleep(1)

    if pendientes:

        print("\nERROR: Servicios no disponibles:")

        for nombre, puerto in pendientes.items():
            print(f"- {nombre}: puerto {puerto}")

        return False

    print("\nTodos los servicios están disponibles.")

    return True


# El código de salida permite que los archivos BAT
# determinen si pueden abrir la aplicación.

if __name__ == "__main__":

    if esperar_servicios():
        sys.exit(0)

    sys.exit(1)
