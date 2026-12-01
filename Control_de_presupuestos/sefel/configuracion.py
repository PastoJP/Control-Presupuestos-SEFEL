import os

# Dirección IP del computador que ejecuta el servidor.
# Por defecto, se utiliza el mismo computador.
HOST = os.environ.get("SEFEL_HOST", "127.0.0.1")

# Intervalo de actualización automática.
# 2000 milisegundos equivalen a dos segundos.
INTERVALO = 2000
