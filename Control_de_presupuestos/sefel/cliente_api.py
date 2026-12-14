# Adaptador HTTP: las vistas conservan las firmas originales de database.py.
import json
import sqlite3
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from .configuracion import HOST
from servidor.operaciones import CATALOGO, GESTION
TOKEN = ""
# Vista o componente ErrorAPI del sistema.
# Agrupa el estado y las operaciones de ErrorAPI dentro del módulo cliente_api.
class ErrorAPI(sqlite3.Error): pass

# Enviamos la solicitud HTTP y procesamos la respuesta del servidor.
# Envía una petición HTTP JSON al servicio correspondiente, incluye el token y convierte fallos en ErrorAPI.
def solicitud(puerto, operacion, datos):
    req = Request(f"http://{HOST}:{puerto}/api/{operacion}/", data=json.dumps(datos).encode(), headers={"Content-Type":"application/json","Authorization":f"Bearer {TOKEN}"},method="POST")
    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        with urlopen(req,timeout=2) as respuesta:
            return json.load(respuesta)
    except HTTPError as e:
        # Controlamos las excepciones que puedan producirse durante la operación.
        try: mensaje=json.load(e).get("error","Error del servidor")
        except ValueError: mensaje="Error del servidor"
        raise ErrorAPI(mensaje) from None
    except (URLError,TimeoutError,OSError,ValueError):
        raise ErrorAPI("Sin conexión con el servidor. Compruebe la red y vuelva a intentar.") from None

# Solicitamos la autenticación y conservamos el token de sesión.
# Solicita autenticación y conserva el token recibido para futuras peticiones.
def login(usuario, clave):
    global TOKEN
    datos=solicitud(8000,"login",{"usuario":usuario,"clave":clave})
    TOKEN=datos["token"]
    return datos["rol"]

# Cerramos la sesión y limpiamos el token local.
# Solicita revocación de sesión y limpia el estado local según la lógica existente.
def logout():
    global TOKEN
    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        if TOKEN: solicitud(8000,"logout",{})
    finally: TOKEN=""

# Creamos operacion.
# Construye una función cliente para invocar una operación autorizada por nombre.
def crear_operacion(nombre,puerto):
    # Enviamos los argumentos de la operación al servidor.
    # Envía los argumentos de la operación al servicio correspondiente.
    def ejecutar(*args,**kwargs):
        return solicitud(puerto,nombre,{"args":args,"kwargs":kwargs})["resultado"]
    return ejecutar

for nombre in CATALOGO: globals()[nombre]=crear_operacion(nombre,8001)
for nombre in GESTION: globals()[nombre]=crear_operacion(nombre,8002)
