"""Inicia y supervisa los tres servicios centrales de SEFEL."""
import os
import sys
import subprocess
import time
from pathlib import Path

from sefel.bloqueo_archivos import bloquear

BASE_DIR = Path(__file__).resolve().parent
SERVICIOS = (("auth", 8000), ("catalogo", 8001), ("gestion", 8002))


def main():
    os.chdir(BASE_DIR)
    # La clave persistente debe quedar en la carpeta del servidor, no en una
    # base temporal ni en el ZIP de distribución.
    os.environ.setdefault("SEFEL_DB_PATH",str(BASE_DIR/"servidor.db"))
    os.environ.setdefault("SEFEL_PRIVADO",str(BASE_DIR/".sefel-private"))
    os.environ.setdefault("SEFEL_TLS","1")
    os.environ.setdefault("SEFEL_BIND","127.0.0.1")
    if os.environ["SEFEL_TLS"]!="1" and os.environ["SEFEL_BIND"]!="127.0.0.1":
        raise RuntimeError("La red requiere HTTPS.")
    # Evita dos arranques simultáneos y bloquea una restauración en curso.
    with bloquear(BASE_DIR, "inicio"):
        # Si quedó un servicio huérfano, no iniciamos otro conjunto.
        from contextlib import ExitStack
        with ExitStack() as comprobacion:
            for servicio, _ in SERVICIOS:
                comprobacion.enter_context(bloquear(BASE_DIR, servicio))

            nueva = not (BASE_DIR / "servidor.db").exists()
            os.environ["DJANGO_SETTINGS_MODULE"] = "servidor.settings"
            import django
            django.setup()
            from sefel.cotizaciones import crear_tablas_cotizaciones
            from sefel.migracion_guiada import preparar_categorias
            from sefel.identificadores import preparar_codigos
            from servidor.seguridad import preparar
            from servidor.mantenimiento import preparar_mantenimiento

            def migrar():
                crear_tablas_cotizaciones()
                if nueva:
                    from cargar_datos_demo import cargar_datos_demo
                    cargar_datos_demo()
                preparar_categorias()
                preparar_codigos()
                preparar()
                preparar_mantenimiento()

            if nueva:
                from respaldos import copiar_base, verificar_integridad, _limpiar, _publicar
                import tempfile
                origen = BASE_DIR / "sefel.db"
                if not origen.is_file():
                    raise FileNotFoundError("Falta la base original sefel.db.")
                fd, nombre = tempfile.mkstemp(dir=BASE_DIR, prefix=".instalacion-", suffix=".tmp")
                os.close(fd)
                temporal = Path(nombre)
                # Toda la carga inicial se realiza en una copia. Si algo
                # falla, el siguiente inicio puede reintentar desde el origen.
                try:
                    copiar_base(origen, temporal)
                    os.environ["SEFEL_DB_PATH"] = str(temporal)
                    migrar()
                    if not verificar_integridad(temporal):
                        raise RuntimeError("La base inicial no superó la verificación.")
                    _publicar(temporal, BASE_DIR / "servidor.db")
                finally:
                    os.environ["SEFEL_DB_PATH"] = str(BASE_DIR / "servidor.db")
                    _limpiar(temporal)
            else:
                migrar()

        if os.environ["SEFEL_TLS"]=="1":
            from servidor.certificados import preparar_certificados
            certificados=preparar_certificados([h.strip() for h in os.environ.get("SEFEL_HOSTS","localhost,127.0.0.1").split(",") if h.strip()])
            for nombre,ruta in zip(("SEFEL_TLS_CERT","SEFEL_TLS_KEY","SEFEL_TLS_CA"),certificados):
                os.environ[nombre]=str(ruta)

        procesos = []
        try:
            for servicio, puerto in SERVICIOS:
                env = dict(os.environ, SEFEL_SERVICIO=servicio)
                procesos.append(subprocess.Popen(
                    [sys.executable, "-m", "servidor.servir", str(puerto)], env=env))
            from servidor.mantenimiento import iniciar_programador
            parar_programador=iniciar_programador()
            print("Servicios iniciados. Ctrl+C para detenerlos.", flush=True)
            while all(p.poll() is None for p in procesos):
                time.sleep(1)
            raise RuntimeError("Un servicio se detuvo. Revise los mensajes del servidor.")
        except KeyboardInterrupt:
            print("\nDeteniendo servicios...")
        finally:
            if "parar_programador" in locals():
                parar_programador()
            for p in procesos:
                if p.poll() is None:
                    p.terminate()
            for p in procesos:
                try:
                    p.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError) as error:
        print(f"Error de inicio: {error}", file=sys.stderr)
        sys.exit(1)
