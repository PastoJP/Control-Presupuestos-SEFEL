"""Copias verificadas y recuperación segura de la base centralizada."""
from contextlib import ExitStack, closing
from datetime import datetime
from pathlib import Path
import os
import sqlite3
import shutil
import tempfile

from sefel.bloqueo_archivos import bloquear, ROLES

BASE_DIR = Path(__file__).resolve().parent
BASE_DATOS = BASE_DIR / "servidor.db"
CARPETA_RESPALDOS = Path.home() / "Respaldos_SEFEL"
TABLAS_REQUERIDAS = {
    "usuarios", "obras", "recursos", "partidas", "apu_detalle",
    "presupuestos", "gastos", "cotizaciones", "cotizacion_detalle",
}
EXTENSIONES = ("-wal", "-shm", "-journal")
# Campos esenciales; códigos y columnas comerciales nuevas se migran al iniciar.
COLUMNAS_REQUERIDAS = {
    "usuarios": {"id", "usuario", "password_hash", "salt", "rol"},
    "obras": {"id", "nombre", "descripcion"},
    "recursos": {"id", "codigo", "nombre", "categoria", "unidad", "precio_unitario", "activo"},
    "partidas": {"id", "codigo", "nombre", "descripcion", "unidad", "activo"},
    "apu_detalle": {"id", "partida_id", "recurso_id", "cantidad"},
    "presupuestos": {"id", "obra_id", "partida", "monto", "partida_id", "cantidad", "precio_unitario"},
    "gastos": {"id", "obra_id", "partida", "concepto", "monto", "fecha"},
    "cotizaciones": {"id", "cliente", "proyecto", "fecha", "vigencia", "gastos_generales", "utilidad", "iva", "estado"},
    "cotizacion_detalle": {"id", "cotizacion_id", "partida_id", "codigo", "nombre", "unidad", "cantidad", "precio_unitario"},
}


def verificar_integridad(ruta):
    """Comprueba estructura, integridad de SQLite y claves foráneas."""
    ruta = Path(ruta).resolve()
    if not ruta.is_file():
        return False
    try:
        # El contexto normal de sqlite3 solo confirma/revierte; closing
        # garantiza que Windows libere el archivo antes de renombrarlo.
        with closing(sqlite3.connect(ruta.as_uri() + "?mode=ro", uri=True)) as c:
            tablas = {fila[0] for fila in c.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )}
            return (TABLAS_REQUERIDAS.issubset(tablas)
                    and all(campos.issubset({fila[1] for fila in c.execute(f"PRAGMA table_info({tabla})")})
                            for tabla, campos in COLUMNAS_REQUERIDAS.items())
                    and c.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
                    and not c.execute("PRAGMA foreign_key_check").fetchall())
    except (sqlite3.Error, OSError):
        return False


def copiar_base(origen, destino):
    """Genera una instantánea consistente, incluso con el servidor activo."""
    origen, destino = Path(origen).resolve(), Path(destino).resolve()
    if origen == destino:
        raise ValueError("El origen y destino deben ser diferentes.")
    # SQLite backup puede esperar indefinidamente ante escrituras continuas.
    # Se establece un límite de tiempo y no se publica una copia incompleta.
    import time
    limite = time.monotonic() + 60

    def progreso(estado, restantes, total):
        if time.monotonic() > limite:
            raise RuntimeError("Tiempo de espera de respaldo agotado. Intente nuevamente.")

    with closing(sqlite3.connect(origen.as_uri() + "?mode=ro", uri=True, timeout=10)) as fuente:
        with closing(sqlite3.connect(destino, timeout=10)) as copia:
            fuente.backup(copia, pages=256, progress=progreso, sleep=0.1)
            # Normalizamos el archivo independiente, sin depender de WAL/SHM.
            copia.execute("PRAGMA journal_mode=DELETE")


def _temporal(carpeta, prefijo):
    """mkstemp reserva un nombre único; cerramos su descriptor de inmediato."""
    descriptor, nombre = tempfile.mkstemp(dir=carpeta, prefix=prefijo, suffix=".tmp")
    os.close(descriptor)
    return Path(nombre)


def _limpiar(ruta):
    """No oculta el error principal si Windows deniega una limpieza."""
    for fichero in (ruta, *(Path(str(ruta) + ext) for ext in EXTENSIONES)):
        try:
            fichero.unlink(missing_ok=True)
        except OSError as error:
            print(f"Advertencia: no pudo retirarse el temporal {fichero.name}: {error}")


def _publicar(temporal, destino):
    # Volcamos la información a disco antes de reemplazar el archivo.
    with temporal.open("rb+") as archivo:
        os.fsync(archivo.fileno())
    # La copia temporal está en el mismo directorio que el destino.
    os.replace(temporal, destino)


def crear_respaldo():
    with bloquear(BASE_DIR, "respaldo"):
        return _crear_respaldo()


def _crear_respaldo():
    """Publica un respaldo solo cuando la copia completa supera las comprobaciones."""
    if not BASE_DATOS.is_file():
        raise FileNotFoundError("No se encontró servidor.db.")
    CARPETA_RESPALDOS.mkdir(parents=True, exist_ok=True)
    fecha = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    destino = CARPETA_RESPALDOS / f"SEFEL_respaldo_{fecha}.db"
    temporal = _temporal(CARPETA_RESPALDOS, ".respaldo-")
    try:
        copiar_base(BASE_DATOS, temporal)
        if not verificar_integridad(temporal):
            raise RuntimeError("El respaldo no superó la verificación de integridad.")
        _publicar(temporal, destino)
    finally:
        _limpiar(temporal)
    print("\nRespaldo creado correctamente.")
    print(f"Ubicación: {destino}")
    print("Integridad: Correcta")
    return destino


def _comprobar_archivos_activos():
    # No se borran los auxiliares: podrían contener transacciones pendientes.
    if any(Path(str(BASE_DATOS) + ext).exists() for ext in EXTENSIONES):
        raise RuntimeError("Existen archivos de transacciones. Detenga el servidor "
                           "correctamente antes de restaurar.")


def recuperar_base(respaldo, proteger_previo=False):
    """Restaura una copia válida sin tocar la base actual hasta finalizar.

    La exclusión por proceso protege de un servicio SEFEL activo o que
    intente iniciarse a la vez. Antes de reemplazar se crea un respaldo de
    seguridad. Todos los tokens y bloqueos antiguos se descartan.
    """
    respaldo = Path(respaldo).resolve()
    if respaldo == BASE_DATOS.resolve():
        raise ValueError("Seleccione un respaldo diferente de la base activa.")
    if not verificar_integridad(respaldo):
        raise RuntimeError("El respaldo seleccionado no es válido.")
    with ExitStack() as bloqueos:
        for nombre in (*ROLES, "respaldo"):
            bloqueos.enter_context(bloquear(BASE_DIR, nombre))
        _comprobar_archivos_activos()
        previo = None
        if BASE_DATOS.exists():
            if verificar_integridad(BASE_DATOS):
                previo = _crear_respaldo_protegido() if proteger_previo else _crear_respaldo()
            else:
                # Si la base activa está dañada, conservar sus bytes en vez de
                # impedir la recuperación. No se anuncia como respaldo válido.
                CARPETA_RESPALDOS.mkdir(parents=True, exist_ok=True)
                carpeta_danada = CARPETA_RESPALDOS
                if proteger_previo:
                    from servidor.secretos import carpeta_privada
                    carpeta_danada = carpeta_privada()
                previo = carpeta_danada / ("SEFEL_base_danada_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".danada")
                copia_previa = _temporal(carpeta_danada, ".respaldo-danado-")
                try:
                    shutil.copyfile(BASE_DATOS, copia_previa)
                    _publicar(copia_previa, previo)
                finally:
                    _limpiar(copia_previa)
                print(f"Advertencia: base actual dañada conservada en {previo}")
        temporal = _temporal(BASE_DIR, ".restauracion-")
        try:
            copiar_base(respaldo, temporal)
            # Transacción explícita: confirmar el borrado y luego cerrar.
            with closing(sqlite3.connect(temporal)) as c, c:
                tablas = {fila[0] for fila in c.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )}
                for tabla in ("sesiones_api", "intentos_api", "desafios_api"):
                    if tabla in tablas:
                        c.execute(f"DELETE FROM {tabla}")
            if not verificar_integridad(temporal):
                raise RuntimeError("La base restaurada no superó la verificación.")
            _comprobar_archivos_activos()
            _publicar(temporal, BASE_DATOS)
        finally:
            _limpiar(temporal)
    return previo


def crear_respaldo_protegido():
    """Copia verificada y cifrada; los temporales sin cifrar son privados."""
    with bloquear(BASE_DIR, "respaldo"):
        return _crear_respaldo_protegido()

def carpeta_cifrada():
    # Cada instalación tiene una identidad persistente para que dos copias
    # de SEFEL en el mismo PC no mezclen respaldos cifrados con distintas claves.
    import secrets
    from servidor.secretos import escribir_una_vez
    identidad=escribir_una_vez("instalacion.id",secrets.token_hex(12).encode()).decode()
    return CARPETA_RESPALDOS / ("instalacion-" + identidad)

def _crear_respaldo_protegido():
    from servidor.secretos import carpeta_privada, cifrador
    privada = carpeta_privada()
    carpeta = carpeta_cifrada()
    carpeta.mkdir(parents=True, exist_ok=True)
    if any(carpeta.glob("*.sefel")) and not (privada/"respaldo.key").is_file():
        raise RuntimeError("Falta la clave de los respaldos existentes. Recupérela antes de continuar.")
    cifrado = cifrador("respaldo.key")
    nombre = "SEFEL_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".sefel"
    destino = carpeta / nombre
    sin_cifrar = _temporal(privada, ".copia-")
    temporal = _temporal(carpeta, ".respaldo-")
    try:
        copiar_base(BASE_DATOS, sin_cifrar)
        if not verificar_integridad(sin_cifrar):
            raise RuntimeError("La copia no superó la verificación de integridad.")
        if sin_cifrar.stat().st_size > 512*1024*1024:
            raise RuntimeError("La base excede el tamaño previsto para el respaldo cifrado.")
        contenido = sin_cifrar.read_bytes()
        protegido = cifrado.encrypt(contenido)
        # Verifica autenticación e igualdad antes de publicar.
        if cifrado.decrypt(protegido) != contenido:
            raise RuntimeError("No fue posible verificar el cifrado.")
        temporal.write_bytes(b"SEFEL1\n" + protegido)
        _publicar(temporal, destino)
        return destino
    finally:
        _limpiar(sin_cifrar)
        _limpiar(temporal)

def recuperar_protegido(ruta):
    from servidor.secretos import carpeta_privada, cifrador
    from cryptography.fernet import InvalidToken
    ruta=Path(ruta)
    if ruta.stat().st_size>720*1024*1024:
        raise ValueError("Archivo fuera del rango admitido.")
    bytes_=ruta.read_bytes()
    if not bytes_.startswith(b"SEFEL1\n"):
        raise ValueError("El archivo no es un respaldo cifrado SEFEL.")
    temporal=_temporal(carpeta_privada(),".recuperacion-")
    try:
        try:
            temporal.write_bytes(cifrador("respaldo.key",crear=False).decrypt(bytes_[7:]))
        except InvalidToken:
            raise ValueError("El respaldo está dañado o la clave no corresponde a esta instalación.") from None
        return recuperar_base(temporal, proteger_previo=True)
    finally:
        _limpiar(temporal)


def restaurar_respaldo():
    archivos = sorted([*CARPETA_RESPALDOS.glob("*.db"), *CARPETA_RESPALDOS.glob("*.sefel"), *carpeta_cifrada().glob("*.sefel")], reverse=True)
    if not archivos:
        print("No existen respaldos disponibles.")
        return
    print("\nRESPALDOS DISPONIBLES\n")
    for numero, archivo in enumerate(archivos, 1):
        print(f"{numero}. {archivo.name}")
    try:
        seleccion = int(input("\nSeleccione un respaldo: "))
    except ValueError:
        print("Debe ingresar un número.")
        return
    if not 1 <= seleccion <= len(archivos):
        print("Selección inválida.")
        return
    print("\nADVERTENCIA: cierre todas las aplicaciones SEFEL y detenga el servidor.")
    print("La información posterior al respaldo quedará en una copia de seguridad.")
    if input("Escriba RESTAURAR para continuar: ").strip() != "RESTAURAR":
        print("Operación cancelada.")
        return
    archivo=archivos[seleccion-1]
    previo = recuperar_protegido(archivo) if archivo.suffix==".sefel" else recuperar_base(archivo)
    print("\nBase de datos restaurada correctamente.")
    if previo:
        print(f"Copia previa: {previo}")
    print("Inicie el servidor y vuelva a iniciar sesión.")


def menu():
    while True:
        print("\n================================\n RESPALDOS Y RECUPERACIÓN SEFEL\n================================")
        print("1. Crear respaldo cifrado\n2. Restaurar respaldo\n3. Verificar base de datos\n4. Salir\n5. Respaldo SQLite sin cifrar (solo mantenimiento local)")
        try:
            opcion = input("\nSeleccione una opción: ")
            if opcion == "1":
                ruta=crear_respaldo_protegido()
                print(f"Respaldo cifrado y verificado: {ruta}")
            elif opcion == "5":
                if input("El respaldo no tendrá cifrado. Escriba CONFIRMAR: ").strip()=="CONFIRMAR":
                    crear_respaldo()
            elif opcion == "2":
                restaurar_respaldo()
            elif opcion == "3":
                print("Base de datos íntegra." if verificar_integridad(BASE_DATOS)
                      else "Error de integridad o base no disponible.")
            elif opcion == "4":
                break
            else:
                print("Opción inválida.")
        except (EOFError, KeyboardInterrupt):
            print("\nOperación interrumpida.")
            break
        except (OSError, sqlite3.Error, RuntimeError, ValueError) as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    menu()
