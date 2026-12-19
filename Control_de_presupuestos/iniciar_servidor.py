"""Inicia y supervisa los tres servicios centrales de SEFEL."""
import os
from datetime import datetime
import sys
import subprocess
import time
from pathlib import Path

from sefel.bloqueo_archivos import bloquear

BASE_DIR = Path(__file__).resolve().parent
SERVICIOS = (("auth", 8000), ("catalogo", 8001), ("gestion", 8002))


def registrar_inicio(etapa, error=None):
    """Registra el estado en la consola y el archivo UTF-8 del servidor.

    Solo registra etapas y códigos técnicos; no incluye claves, contraseñas,
    rutas privadas ni contenido de registros de usuarios.
    """
    linea = f"{datetime.now().isoformat(timespec='seconds')} | {etapa}"
    if error is not None:
        linea += f" | {type(error).__name__}"
        for nombre in ("errno", "winerror", "returncode"):
            codigo = getattr(error, nombre, None)
            if isinstance(codigo, int):
                linea += f" | {nombre}={codigo}"
    try:
        with (BASE_DIR / "servidor_inicio.log").open("a", encoding="utf-8") as registro:
            registro.write(linea + "\n")
    except OSError:
        # Un problema con el registro no impide el cierre del servidor.
        print("No se pudo escribir servidor_inicio.log.", flush=True)
    print(linea, flush=True)


def preparar_carpeta_privada():
    """Verifica la carpeta antes de abrir la base o generar secretos."""
    from servidor.secretos import carpeta_privada
    registrar_inicio("Inicio directo: comprobando carpeta privada")
    try:
        carpeta_privada()
    except Exception as error:
        registrar_inicio("Preparación de permisos interrumpida; no se inician servicios", error)
        raise
    registrar_inicio("Permisos de la carpeta privada comprobados")


def detener_procesos(procesos):
    """Detiene y recoge únicamente procesos propios del supervisor.

    Si un proceso falla al terminar, se intenta cerrar el resto igualmente.
    Las esperas tienen límite; el código de salida se conserva en el registro.
    """
    errores = []
    for proceso in procesos:
        try:
            if proceso.poll() is None:
                proceso.terminate()
        except OSError as error:
            errores.append(error)
    for proceso in procesos:
        try:
            try:
                proceso.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proceso.kill()
                proceso.wait(timeout=5)
            if proceso.poll() is not None:
                print(f"Servicio detenido: PID {proceso.pid}, salida {proceso.returncode}.", flush=True)
            else:
                errores.append(RuntimeError("El proceso no informó un cierre confirmado."))
        except (OSError, subprocess.TimeoutExpired) as error:
            errores.append(error)
    if errores:
        raise RuntimeError("No se confirmó el cierre de todos los servicios.") from errores[0]


def main():
    """Inicializa la base central, migra sus tablas, prepara certificados e inicia los tres servicios."""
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

            # El antiguo panel realizaba esta comprobación. El supervisor
            # directo la conserva, bajo el bloqueo, antes de tocar la base.
            preparar_carpeta_privada()
            registrar_inicio("Preparando base central")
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
                """Aplica cambios compatibles de esquema, códigos, seguridad y mantenimiento a la base disponible."""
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
            registrar_inicio("Preparando certificados HTTPS")
            from servidor.certificados import preparar_certificados
            certificados=preparar_certificados([h.strip() for h in os.environ.get("SEFEL_HOSTS","localhost,127.0.0.1").split(",") if h.strip()])
            for nombre,ruta in zip(("SEFEL_TLS_CERT","SEFEL_TLS_KEY","SEFEL_TLS_CA"),certificados):
                os.environ[nombre]=str(ruta)

        procesos = []
        try:
            for servicio, puerto in SERVICIOS:
                registrar_inicio(f"Iniciando servicio {servicio} (puerto {puerto})")
                env = dict(os.environ, SEFEL_SERVICIO=servicio)
                # En el flujo gráfico, los servicios conservan las salidas
                # del supervisor en el registro, sin invocar una consola.
                opciones = {}
                if os.environ.get("SEFEL_STOP_FILE") and sys.stdout is not None and sys.stderr is not None:
                    opciones.update(stdout=sys.stdout, stderr=sys.stderr, stdin=subprocess.DEVNULL)
                procesos.append(subprocess.Popen(
                    [sys.executable, "-m", "servidor.servir", str(puerto)], env=env, **opciones))
            from servidor.mantenimiento import iniciar_programador
            parar_programador=iniciar_programador()
            señal = os.environ.get("SEFEL_STOP_FILE")
            registrar_inicio("Procesos de servicio iniciados; comprobación HTTPS pendiente. " +
                             ("Cierre desde la ventana SEFEL." if señal else "Ctrl+C para detenerlos."))
            while all(p.poll() is None for p in procesos):
                if señal and Path(señal).is_file():
                    return
                time.sleep(1)
            fallos = [f"{nombre}: salida {proceso.returncode}"
                      for (nombre, _), proceso in zip(SERVICIOS, procesos)
                      if proceso.poll() is not None]
            raise RuntimeError("Un servicio se detuvo: " + "; ".join(fallos))
        except KeyboardInterrupt:
            registrar_inicio("Cierre de servidor solicitado desde la consola")
        finally:
            try:
                if "parar_programador" in locals():
                    parar_programador()
            finally:
                # Un error de la tarea de respaldos no impide cerrar los servicios.
                detener_procesos(procesos)
                registrar_inicio("Servicios detenidos")



if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        registrar_inicio("No se pudo completar el inicio del servidor", error)
        print("Consulte servidor_inicio.log. Si hay una alerta de seguridad, deténgase.", file=sys.stderr)
        sys.exit(1)
