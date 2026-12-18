"""Configuración de conexión compartida por cliente, lanzador y comprobación."""
import os
import ssl
from pathlib import Path

HOST=os.environ.get("SEFEL_HOST","127.0.0.1")
TLS=os.environ.get("SEFEL_TLS","0")=="1"  # Abrir_SEFEL configura HTTPS por defecto.
INTERVALO=2000
VERSION="3.1.2"
CERTIFICADO=Path(os.environ.get("SEFEL_CERTIFICADO") or
                 Path(__file__).resolve().parent.parent/"certificado_SEFEL.pem")

def url_servicio(puerto, operacion):
    return f"{'https' if TLS else 'http'}://{HOST}:{puerto}/api/{operacion}/"

def contexto_tls():
    # No se utiliza CERT_NONE, ni se confía en cualquier certificado.
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    ctx.load_verify_locations(cafile=str(CERTIFICADO))
    return ctx
