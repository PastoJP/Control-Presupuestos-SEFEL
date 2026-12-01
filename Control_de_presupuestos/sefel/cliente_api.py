# Adaptador HTTP: las vistas conservan las firmas originales de database.py.
import json
import sqlite3
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from .configuracion import HOST
from servidor.operaciones import CATALOGO, GESTION
TOKEN = ""
class ErrorAPI(sqlite3.Error): pass

def solicitud(puerto, operacion, datos):
    req = Request(f"http://{HOST}:{puerto}/api/{operacion}/", data=json.dumps(datos).encode(), headers={"Content-Type":"application/json","Authorization":f"Bearer {TOKEN}"},method="POST")
    try:
        with urlopen(req,timeout=2) as respuesta:
            return json.load(respuesta)
    except HTTPError as e:
        try: mensaje=json.load(e).get("error","Error del servidor")
        except ValueError: mensaje="Error del servidor"
        raise ErrorAPI(mensaje) from None
    except (URLError,TimeoutError,OSError,ValueError):
        raise ErrorAPI("Sin conexión con el servidor. Compruebe la red y vuelva a intentar.") from None

def login(usuario, clave):
    global TOKEN
    datos=solicitud(8000,"login",{"usuario":usuario,"clave":clave})
    TOKEN=datos["token"]
    return datos["rol"]

def logout():
    global TOKEN
    try:
        if TOKEN: solicitud(8000,"logout",{})
    finally: TOKEN=""

def crear_operacion(nombre,puerto):
    def ejecutar(*args,**kwargs):
        return solicitud(puerto,nombre,{"args":args,"kwargs":kwargs})["resultado"]
    return ejecutar

for nombre in CATALOGO: globals()[nombre]=crear_operacion(nombre,8001)
for nombre in GESTION: globals()[nombre]=crear_operacion(nombre,8002)
