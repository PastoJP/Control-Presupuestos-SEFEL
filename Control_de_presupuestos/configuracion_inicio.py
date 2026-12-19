"""Preferencias de esta copia portátil; no contiene credenciales ni claves."""
from dataclasses import dataclass
import ipaddress
import json
import os
from pathlib import Path
import ssl
import tempfile

ARCHIVO = "conexion_equipo.json"
ABRIR_CONFIGURACION = 75
ABRIR_RECUPERACION = 76


@dataclass(frozen=True)
class Preferencia:
    modo: str = "local"
    host: str = "127.0.0.1"
    certificado: str = ""


def validar(preferencia, raiz):
    """Valida los valores externos; una configuración dañada nunca abre otra base."""
    if preferencia.modo == "local":
        return Preferencia()
    if preferencia.modo not in ("compartido", "remoto"):
        raise ValueError("Seleccione una modalidad de conexión válida.")
    try:
        ip = ipaddress.IPv4Address(preferencia.host.strip())
    except (ValueError, AttributeError):
        raise ValueError("Introduzca la dirección IPv4 del equipo servidor, por ejemplo 192.168.1.10.") from None
    if ip.is_unspecified or ip.is_multicast or ip.is_loopback or str(ip) == "255.255.255.255":
        raise ValueError("Indique una IPv4 de red válida, distinta de la dirección local 127.0.0.1.")
    if preferencia.modo == "compartido":
        return Preferencia("compartido", str(ip))
    if not preferencia.certificado:
        raise ValueError("Seleccione el certificado público entregado por el administrador.")
    archivo = Path(preferencia.certificado)
    if not archivo.is_absolute():
        archivo = raiz / archivo
    archivo = archivo.resolve()
    if not archivo.is_file():
        raise ValueError("No se encontró el certificado público. Selecciónelo nuevamente.")
    try:
        contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        contexto.load_verify_locations(cafile=str(archivo))
    except (OSError, ValueError):
        raise ValueError("El certificado público no es válido. Solicite el archivo PEM al administrador.") from None
    # Las rutas internas se guardan relativas para conservar la portabilidad.
    return Preferencia("remoto", str(ip), str(archivo.relative_to(raiz)) if archivo.is_relative_to(raiz) else str(archivo))


def leer(raiz):
    p = raiz / ARCHIVO
    try:
        texto = p.read_text(encoding="utf-8")
    except FileNotFoundError:
        return Preferencia()
    try:
        datos = json.loads(texto)
        if not isinstance(datos, dict) or set(datos) != {"modo", "host", "certificado"} or not all(isinstance(v, str) for v in datos.values()):
            raise ValueError()
        return Preferencia(**datos)
    except (ValueError, TypeError):
        raise ValueError("La configuración de conexión está dañada. Revise la configuración antes de continuar.") from None


def guardar(raiz, preferencia):
    """Solo publica una configuración completa, después de validar sus campos."""
    p = validar(preferencia, raiz)
    fd, temporal = tempfile.mkstemp(dir=raiz, prefix=".conexion-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as archivo:
            json.dump(vars(p), archivo, ensure_ascii=False, indent=2)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, raiz / ARCHIVO)
    finally:
        Path(temporal).unlink(missing_ok=True)
    return p


def preparar(raiz, preferencia):
    """Devuelve el modo interno y el entorno HTTPS de la única conexión elegida."""
    from sesion_gui import construir_entorno
    p = validar(preferencia, raiz)
    if p.modo == "remoto":
        modo = "cliente"
        env = construir_entorno(raiz, modo, p.host, raiz / p.certificado)
    elif p.modo == "compartido":
        modo = "red"
        env = construir_entorno(raiz, modo, p.host, red=True)
    else:
        modo = "servidor"
        env = construir_entorno(raiz, modo)
    env["SEFEL_INICIO_AUTOMATICO"] = "1"
    env["SEFEL_MODO_EQUIPO"] = p.modo
    return modo, env
