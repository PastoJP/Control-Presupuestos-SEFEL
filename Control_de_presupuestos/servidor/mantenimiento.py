"""Índices, revisión incremental y respaldos diarios administrables."""
import threading
import sqlite3
import time
from pathlib import Path

from sefel import database as db
from sefel.validaciones import ErrorValidacion
from . import seguridad

TABLAS = ("obras","recursos","partidas","apu_detalle","presupuestos","gastos","cotizaciones","cotizacion_detalle")


def preparar_mantenimiento():
    """Migración sin eliminar registros; índices de relaciones y consultas."""
    with db.obtener_conexion() as c:
        c.execute("BEGIN IMMEDIATE")
        for tabla,columna in (("presupuestos","obra_id"),("presupuestos","partida_id"),
                              ("gastos","obra_id"),("apu_detalle","partida_id"),
                              ("apu_detalle","recurso_id"),("cotizacion_detalle","cotizacion_id"),
                              ("cotizaciones","estado"),("cotizaciones","fecha")):
            c.execute(f"CREATE INDEX IF NOT EXISTS idx_sefel_{tabla}_{columna} ON {tabla}({columna})")
        c.execute("CREATE TABLE IF NOT EXISTS revision_sefel(id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL)")
        c.execute("INSERT OR IGNORE INTO revision_sefel VALUES (1,0)")
        # SQLite actualiza la revisión en la misma transacción que el dato.
        # Ya no hay que leer y serializar todas las tablas cada dos segundos.
        for tabla in TABLAS:
            for accion in ("INSERT","UPDATE","DELETE"):
                c.execute(f"""CREATE TRIGGER IF NOT EXISTS rev_{tabla}_{accion.lower()}
                       AFTER {accion} ON {tabla} BEGIN
                       UPDATE revision_sefel SET revision=revision+1 WHERE id=1;
                       END""")
        c.execute("""CREATE TABLE IF NOT EXISTS config_respaldos(id INTEGER PRIMARY KEY CHECK(id=1),
                  habilitado INTEGER NOT NULL DEFAULT 1, intervalo INTEGER NOT NULL DEFAULT 24,
                  ultimo REAL, nombre TEXT, error TEXT NOT NULL DEFAULT '')""")
        c.execute("INSERT OR IGNORE INTO config_respaldos(id) VALUES (1)")


def revision():
    """Devuelve el indicador de revisión para que los clientes detecten cambios."""
    with db.obtener_conexion() as c:
        # Si se restaurase una copia histórica, los tokens restaurados se
        # invalidan. El nuevo cliente leerá la revisión inicial.
        return c.execute("SELECT revision FROM revision_sefel WHERE id=1").fetchone()[0]


def consultar_estado(actor):
    """Comprueba permisos y consulta el estado de programación y último respaldo."""
    with db.obtener_conexion() as c:
        seguridad.exigir_admin(c,actor)
        return _estado(c)


def _estado(c):
    """Recupera la configuración de mantenimiento usando una conexión abierta."""
    habilitado,intervalo,ultimo,nombre,error=c.execute(
        "SELECT habilitado,intervalo,ultimo,nombre,error FROM config_respaldos WHERE id=1").fetchone()
    return dict(habilitado=bool(habilitado),intervalo=intervalo,ultimo=ultimo,nombre=nombre,error=error)


def configurar(actor,habilitado,intervalo):
    """Valida y actualiza el intervalo y habilitación de respaldos programados."""
    if type(habilitado) is not bool or type(intervalo) is not int or not 1<=intervalo<=168:
        raise ErrorValidacion("El intervalo debe ser un número entero entre 1 y 168 horas.")
    with db.obtener_conexion() as c:
        seguridad.exigir_admin(c,actor)
        c.execute("UPDATE config_respaldos SET habilitado=?,intervalo=? WHERE id=1",(int(habilitado),intervalo))
        seguridad.auditar(c,actor,"Programación de respaldos modificada")
    return True


def ejecutar(actor=None):
    """Genera un respaldo protegido y registra su resultado para informar al administrador."""
    if actor:
        with db.obtener_conexion() as c:
            seguridad.exigir_admin(c,actor)
    from respaldos import crear_respaldo_protegido
    try:
        ruta=crear_respaldo_protegido()
    except (OSError,RuntimeError,ValueError,sqlite3.Error) as error:
        with db.obtener_conexion() as c:
            # No se registran rutas privadas ni secretos.
            c.execute("UPDATE config_respaldos SET error=? WHERE id=1",
                      ("No se pudo generar un respaldo. Revise espacio, permisos y clave de recuperación.",))
            seguridad.auditar(c,actor or "Sistema","Respaldo no completado")
        raise ErrorValidacion("No se pudo completar el respaldo. Revise el estado y el espacio disponible.") from error
    with db.obtener_conexion() as c:
        c.execute("UPDATE config_respaldos SET ultimo=?,nombre=?,error='' WHERE id=1",(time.time(),ruta.name))
        seguridad.auditar(c,actor or "Sistema","Respaldo cifrado verificado")
        return _estado(c)


def iniciar_programador():
    """Una tarea por supervisor. No borra copias antiguas sin autorización."""
    detener=threading.Event()
    def ciclo():
        while not detener.is_set():
            try:
                with db.obtener_conexion() as c:
                    estado=_estado(c)
                if estado["habilitado"] and (estado["ultimo"] is None or
                    time.time()-estado["ultimo"]>=estado["intervalo"]*3600):
                    ejecutar()
            except Exception:
                # Reintenta cada cinco minutos; el estado se conserva.
                pass
            detener.wait(300)
    hilo=threading.Thread(target=ciclo,daemon=True,name="respaldos-SEFEL")
    hilo.start()
    def cerrar():
        detener.set()
        hilo.join(timeout=65)
    return cerrar
