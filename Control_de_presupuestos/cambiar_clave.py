"""Herramienta local para actualizar credenciales sin modificar datos de obras.

Ejecutar únicamente en el equipo servidor, con los servicios detenidos.
La contraseña se introduce sin mostrarla ni almacenarla en texto plano.
"""
from contextlib import ExitStack
from getpass import getpass
from pathlib import Path
import os

from sefel import database as db
from sefel.bloqueo_archivos import bloquear, ROLES

BASE_DIR = Path(__file__).resolve().parent


def cambiar_clave(usuario, clave):
    from servidor.seguridad import validar_clave
    validar_clave(clave, usuario)
    salt, hash_clave = db.generar_hash_contrasena(clave)
    with db.obtener_conexion() as conexion:
        conexion.execute("BEGIN IMMEDIATE")
        fila = conexion.execute("UPDATE usuarios SET salt=?, password_hash=? WHERE usuario=?",
                               (salt, hash_clave, usuario))
        if fila.rowcount != 1:
            raise ValueError("No se pudo actualizar la cuenta indicada.")
        tablas = {r[0] for r in conexion.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        columnas={r[1] for r in conexion.execute("PRAGMA table_info(usuarios)")}
        if "debe_cambiar" in columnas:
            conexion.execute("UPDATE usuarios SET debe_cambiar=0 WHERE usuario=?",(usuario,))
            if "solo_local" in columnas:
                conexion.execute("UPDATE usuarios SET solo_local=0 WHERE usuario=?",(usuario,))
        if "desafios_api" in tablas:
            conexion.execute("DELETE FROM desafios_api WHERE usuario=?",(usuario,))
        if "eventos_seguridad" in tablas:
            from servidor.seguridad import auditar
            auditar(conexion,usuario,"Recuperación local de credenciales")
        if "sesiones_api" in tablas:
            conexion.execute("DELETE FROM sesiones_api WHERE usuario=?", (usuario,))
        if "intentos_api" in tablas:
            conexion.execute("DELETE FROM intentos_api WHERE usuario=?", ("cuenta:" + usuario.casefold(),))


def main():
    os.environ["SEFEL_DB_PATH"] = str(BASE_DIR / "servidor.db")
    with ExitStack() as bloqueos:
        for nombre in ROLES:
            bloqueos.enter_context(bloquear(BASE_DIR, nombre))
        if not db.base_datos_existe():
            raise FileNotFoundError("Inicie primero SEFEL para crear la base central.")
        usuario = input("Usuario que desea actualizar: ").strip()
        clave = getpass("Nueva contraseña (mínimo 15 caracteres): ")
        if clave != getpass("Repita la contraseña: "):
            raise ValueError("Las contraseñas no coinciden.")
        cambiar_clave(usuario, clave)
    print("Contraseña actualizada. Inicie el servidor e ingrese con la nueva contraseña.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as error:
        print(f"No se pudo cambiar la contraseña: {error}")
    except (EOFError, KeyboardInterrupt):
        print("\nOperación cancelada.")

    # Mantiene el resultado visible al abrir desde el ejecutable.
    try: input("\nPulse Enter para cerrar…")
    except (EOFError,KeyboardInterrupt): pass
