"""Servidor WSGI con TLS; se ejecuta un proceso por servicio en Windows."""
import os
import ssl
import sys
from pathlib import Path

from sefel.bloqueo_archivos import bloquear

def main():
    servicio=os.environ["SEFEL_SERVICIO"]
    if servicio not in ("auth","catalogo","gestion"):
        raise ValueError("Servicio desconocido.")
    puerto=int(sys.argv[1])
    bind=os.environ.get("SEFEL_BIND","127.0.0.1")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE","servidor.settings")
    from django.core.wsgi import get_wsgi_application
    from cheroot.wsgi import Server
    from cheroot.ssl.builtin import BuiltinSSLAdapter
    with bloquear(Path(__file__).resolve().parent.parent,servicio):
        servidor=Server((bind,puerto),get_wsgi_application(),numthreads=8)
        if os.environ.get("SEFEL_TLS")=="1":
            adaptador=BuiltinSSLAdapter(os.environ["SEFEL_TLS_CERT"],os.environ["SEFEL_TLS_KEY"],
                                       os.environ["SEFEL_TLS_CA"])
            adaptador.context.minimum_version=ssl.TLSVersion.TLSv1_2
            servidor.ssl_adapter=adaptador
        elif bind not in ("127.0.0.1","::1"):
            raise RuntimeError("HTTP sin cifrar solo está permitido en el modo local.")
        # El límite se verifica también dentro de Django.
        servidor.max_request_body_size=65536
        try:
            servidor.start()
        except KeyboardInterrupt:
            pass
        finally:
            servidor.stop()

if __name__=="__main__":
    main()
