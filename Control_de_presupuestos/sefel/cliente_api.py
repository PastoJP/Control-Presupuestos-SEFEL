"""Adaptador HTTP compatible con las funciones de las vistas existentes."""
import json
import sqlite3
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from .configuracion import HOST, TLS, url_servicio, contexto_tls
import threading
import time
import secrets
import hashlib
from servidor.operaciones import CATALOGO, GESTION, LECTURA

TOKEN = ""
USUARIO = ""
ROL = ""
ACTIVIDAD = 0.0
ULTIMO_ENVIO_ACTIVIDAD = 0.0
AUTOMATICA = False
# El servidor espera hasta diez segundos por una escritura SQLite.
# Darle más tiempo reduce el riesgo de informar un error tras un guardado.
TIMEOUT = 15
PENDIENTES={}
CON_COMPROBANTE={"agregar_obra","agregar_gasto","crear_proyecto_guiado"}


class ErrorAPI(sqlite3.Error):
    def __init__(self, mensaje, estado=None, detalles=None):
        """Conserva el mensaje de error, código HTTP y detalles de respuesta para mostrar el aviso adecuado."""
        super().__init__(mensaje)
        self.estado = estado
        self.detalles = detalles if isinstance(detalles, dict) else {}


def solicitud(puerto, operacion, datos, *, token=None):
    """Diferencia errores de red, sesión y validación; no reintenta escrituras."""
    activo = TOKEN if token is None else token
    es_escritura = operacion in (set(CATALOGO + GESTION) - LECTURA)
    try:
        datos = dict(datos)
        if AUTOMATICA:
            datos["_automatica"] = True
        cuerpo = json.dumps(datos, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeError):
        raise ErrorAPI("Los datos ingresados no son válidos.", 400) from None
    req = Request(url_servicio(puerto, operacion), data=cuerpo,
                  headers={"Content-Type": "application/json",
                           "Authorization": f"Bearer {activo}"},
                  method="POST")
    try:
        tiempo = 3 if operacion=="revision" else (80 if operacion=="crear_respaldo" else TIMEOUT)
        if TLS:
            # En modo HTTPS no se sigue una redirección ni se envía el token a otro host.
            from urllib.request import build_opener, HTTPSHandler, HTTPRedirectHandler, ProxyHandler
            class SinRedireccion(HTTPRedirectHandler):
                def redirect_request(self,*args,**kwargs):
                    return None
            contexto=contexto_tls()
            abrir=build_opener(ProxyHandler({}),HTTPSHandler(context=contexto),SinRedireccion()).open
        else:
            abrir=urlopen
        with abrir(req, timeout=tiempo) as respuesta:
            resultado = json.load(respuesta)
            if not isinstance(resultado, dict):
                raise ValueError("Respuesta no válida")
            return resultado
    except HTTPError as error:
        datos_error = None
        try:
            with error:
                datos_error = json.load(error)
            mensaje = datos_error.get("error") if isinstance(datos_error, dict) else None
        except (ValueError, OSError):
            mensaje = None
        if not isinstance(mensaje, str):
            mensaje = "El servidor no pudo completar la operación."
        raise ErrorAPI(mensaje, error.code, datos_error) from None
    except (URLError, TimeoutError, OSError, ValueError):
        mensaje = "Sin conexión con el servidor. Compruebe la red y vuelva a intentar."
        if es_escritura:
            mensaje = ("No se pudo confirmar el guardado. Compruebe si el registro "
                       "ya existe antes de volver a guardarlo.")
        raise ErrorAPI(mensaje) from None


def _activar_sesion(usuario, datos):
    """Guarda el token y rol devueltos por el servidor y reinicia el estado de solicitudes pendientes."""
    global TOKEN, USUARIO, ROL, ACTIVIDAD, ULTIMO_ENVIO_ACTIVIDAD
    if not isinstance(datos.get("token"), str) or datos.get("rol") not in ("administrador", "gerencia"):
        raise ErrorAPI("El servidor devolvió una respuesta de acceso inválida.")
    PENDIENTES.clear()
    TOKEN = datos["token"]
    USUARIO, ROL = usuario, datos["rol"]
    ACTIVIDAD = time.monotonic()
    ULTIMO_ENVIO_ACTIVIDAD = 0
    return ROL

def login(usuario,clave):
    """Solicita autenticación con usuario y contraseña, sin crear tokens en el cliente."""
    datos=solicitud(8000,"login",{"usuario":usuario,"clave":clave},token="")
    return _activar_sesion(usuario,datos)

def completar_acceso(usuario,ticket,**datos):
    """Conserva la compatibilidad con el endpoint anterior de desafío de acceso."""
    resultado=solicitud(8000,"completar_acceso",{"ticket":ticket,**datos},token="")
    return _activar_sesion(usuario,resultado)

def cancelar_acceso(ticket):
    """Solicita al servidor cancelar un desafío anterior si todavía existe."""
    try:
        solicitud(8000,"cancelar_acceso",{"ticket":ticket},token="")
    except ErrorAPI:
        pass

def registrar_actividad():
    """Marca una interacción del usuario para la siguiente comprobación de presencia."""
    global ACTIVIDAD
    if TOKEN:
        ACTIVIDAD=time.monotonic()

def actividad_pendiente():
    """Consume la marca de interacción para no renovar inactividad por consultas automáticas."""
    global ULTIMO_ENVIO_ACTIVIDAD
    # Una revisión envía el pulso únicamente si hubo una interacción nueva.
    pendiente=ACTIVIDAD > ULTIMO_ENVIO_ACTIVIDAD
    if pendiente:
        ULTIMO_ENVIO_ACTIVIDAD=ACTIVIDAD
    return pendiente

def auth(operacion, **datos):
    """Envía una operación autenticada al servicio de cuentas y administración."""
    return solicitud(8000,operacion,datos)["resultado"]



def logout():
    """Solicita revocar la sesión y limpia credenciales y comprobantes locales."""
    global TOKEN, USUARIO, ROL
    token = TOKEN
    TOKEN = ""
    USUARIO = ROL = ""
    PENDIENTES.clear()
    if token:
        solicitud(8000, "logout", {}, token=token)


def crear_operacion(nombre, puerto):
    """Construye el proxy de una operación autorizada para el servicio que le corresponde."""
    def ejecutar(*args, **kwargs):
        # Solo las operaciones que guardan comprobante dentro de su propia
        # transacción pueden reintentarse manualmente sin repetir la escritura.
        """Serializa argumentos y mantiene comprobantes de reintento para las altas compatibles."""
        clave=None
        if nombre in CON_COMPROBANTE and "solicitud_id" not in kwargs:
            clave=hashlib.sha256(json.dumps([TOKEN,nombre,args,kwargs],sort_keys=True,default=str).encode()).hexdigest()
            if clave not in PENDIENTES:
                if len(PENDIENTES)>=64:PENDIENTES.pop(next(iter(PENDIENTES)))
                PENDIENTES[clave]=secrets.token_hex(16)
            kwargs["solicitud_id"]=PENDIENTES[clave]
        try:
            respuesta=solicitud(puerto,nombre,{"args":args,"kwargs":kwargs})
        except ErrorAPI as error:
            if clave and error.estado is not None and error.estado<500:
                PENDIENTES.pop(clave,None)
            raise
        if "resultado" not in respuesta:raise ErrorAPI("Respuesta inesperada del servidor.")
        if clave:PENDIENTES.pop(clave,None)
        return respuesta["resultado"]
    return ejecutar


for nombre in CATALOGO:
    globals()[nombre] = crear_operacion(nombre, 8001)
for nombre in GESTION:
    globals()[nombre] = crear_operacion(nombre, 8002)
