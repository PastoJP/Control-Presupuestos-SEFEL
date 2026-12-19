"""Comprobación HTTPS y ciclo de apertura del selector SEFEL.

Esta comprobación verifica disponibilidad, no analiza malware. Mantiene
la identidad TLS del servidor y los tres microservicios.
"""
import ipaddress
import http.client
import json
from pathlib import Path
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request

SERVICIOS = ((8000, "auth"), (8001, "catalogo"), (8002, "gestion"))
ROOT = Path(__file__).resolve().parent


class ErrorArranque(RuntimeError):
    """Un inicio que no debe presentarse al usuario como conexión exitosa."""


class SinRedireccion(urllib.request.HTTPRedirectHandler):
    """Una redirección no es la respuesta del servicio que buscamos."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def verificar_ronda(host, certificado):
    """Comprueba los tres servicios por HTTPS dentro de una misma ronda.

    La dirección y el certificado se reciben explícitamente; no se cambia
    el entorno global de Python ni se acepta un certificado desconocido.
    """
    try:
        host = str(ipaddress.IPv4Address(host))
        contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        contexto.minimum_version = ssl.TLSVersion.TLSv1_2
        contexto.load_verify_locations(cafile=str(certificado))
        # Conexión directa al servidor indicado por el usuario. No se aceptan
        # redirecciones a otros destinos como prueba de disponibilidad.
        cliente = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPSHandler(context=contexto),
            SinRedireccion(),
        )
        for puerto, servicio in SERVICIOS:
            with cliente.open(f"https://{host}:{puerto}/api/estado/", timeout=2) as r:
                # El estado es una respuesta JSON pequeña. No leemos
                # respuestas arbitrariamente grandes en el lanzador.
                contenido = r.read(16385)
                if len(contenido) > 16384:
                    return False
                datos = json.loads(contenido)
                if (r.status != 200 or not isinstance(datos, dict)
                        or datos.get("estado") != "activo"
                        or datos.get("servicio") != servicio):
                    return False
    except (OSError, ValueError, http.client.HTTPException):
        return False
    return True


def esperar_conexion(host, certificado, proceso=None, plazo=30):
    """Espera una ronda completa y detiene la espera si el supervisor finaliza.

    No crea procesos adicionales ni reinicia un supervisor que terminó. El límite
    es aproximado: una ronda en curso puede añadir tiempo de espera de red.
    """
    limite = time.monotonic() + plazo
    while time.monotonic() < limite:
        if proceso is not None and proceso.poll() is not None:
            raise ErrorArranque(
                "El supervisor del servidor terminó antes de conectar. Revise "
                "servidor_inicio.log y las notificaciones de seguridad. "
                "No reintente si hay una alerta del antivirus."
            )
        if verificar_ronda(host, certificado):
            if proceso is not None and proceso.poll() is not None:
                raise ErrorArranque("El servidor se cerró durante el arranque. No se abrirá SEFEL.")
            return True
        time.sleep(min(1.0, max(0, limite - time.monotonic())))
    return False


def abrir_supervisor(raiz, env):
    """Restablece el inicio directo y visible de SEFEL 3.1.2.

    La ventana de conexión es gráfica; la consola visible del supervisor
    permite ver el progreso y terminar con Ctrl+C. Se conserva el mismo
    entorno virtual y no se cambian políticas ni protecciones del sistema.
    """
    interprete = Path(sys.executable)
    opciones = {}
    if sys.platform == "win32":
        # El intérprete de consola del mismo entorno virtual permite que
        # Windows muestre la consola del servidor y su salida normal.
        if interprete.name.casefold() == "pythonw.exe":
            interprete = interprete.with_name("python.exe")
        if not interprete.is_file():
            raise ErrorArranque("No se encuentra Python de consola en el entorno instalado.")
        opciones["creationflags"] = subprocess.CREATE_NEW_CONSOLE
    entorno = dict(env, PYTHONUNBUFFERED="1")
    # El cierre directo usa Ctrl+C, no el marcador del antiguo panel.
    entorno.pop("SEFEL_STOP_FILE", None)
    return subprocess.Popen(
        [str(interprete), str(raiz / "iniciar_servidor.py")],
        cwd=raiz, env=entorno, **opciones
    )


def preparar_conexion(env, servidor, raiz=ROOT):
    """Reutiliza el servidor disponible o inicia su supervisor directo.

    Cliente nunca inicia servicios locales; si un proceso termina con
    error, la verificación no lo relanza ni afirma que hay conexión.
    """
    host, certificado = env["SEFEL_HOST"], env["SEFEL_CERTIFICADO"]
    if verificar_ronda(host, certificado):
        return True
    proceso = abrir_supervisor(raiz, env) if servidor else None
    return esperar_conexion(host, certificado, proceso)
