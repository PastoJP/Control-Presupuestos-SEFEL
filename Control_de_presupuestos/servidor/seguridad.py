# Sesiones revocables y bloqueo persistente, compartidos por los procesos.
import hashlib
import secrets
import time
from sefel import database as db

def preparar():
    with db.obtener_conexion() as c:
        c.execute("CREATE TABLE IF NOT EXISTS sesiones_api (token TEXT PRIMARY KEY, usuario TEXT NOT NULL, vence REAL NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS intentos_api (usuario TEXT PRIMARY KEY, intentos INTEGER, vence REAL)")

def huella(token):
    return hashlib.sha256(token.encode()).hexdigest()

# El servidor controla el bloqueo por cuenta y origen, incluso si cambia el usuario.
def ingresar(usuario, clave, origen="local", mfa=""):
    import math
    ahora = time.time()
    claves = ("cuenta:" + usuario.casefold(), "origen:" + origen)
    with db.obtener_conexion() as c:
        c.execute("BEGIN IMMEDIATE")
        filas = [c.execute("SELECT intentos, vence FROM intentos_api WHERE usuario=?", (k,)).fetchone() for k in claves]
        espera = max([f[1]-ahora for f in filas if f and f[0]>=3] or [0])
        if espera > 0:
            return {"error": f"Acceso bloqueado. Espere {math.ceil(espera)} segundos."}, 429
        fila = c.execute("SELECT usuario,password_hash,salt,rol FROM usuarios WHERE usuario=?", (usuario,)).fetchone()
        valido = db.verificar_hash_contrasena(clave, fila[2], fila[1]) if fila else bool(db.generar_hash_contrasena(clave) and False)
        if not valido or fila[3] not in ("administrador", "gerencia"):
            for k,f in zip(claves,filas):
                n = (f[0] if f and f[1]>ahora else 0)+1
                c.execute("INSERT OR REPLACE INTO intentos_api VALUES (?,?,?)", (k,n,ahora+(60 if n>=3 else 300)))
            bloqueado = any((f[0] if f and f[1]>ahora else 0)+1>=3 for f in filas)
            return {"error": "Acceso bloqueado durante 60 segundos." if bloqueado else "Usuario o contraseña incorrectos."}, 429 if bloqueado else 401
        usuario, _, _, rol = fila
        # Una sesión por cuenta, con comprobación e inserción en la misma transacción.
        c.execute("DELETE FROM sesiones_api WHERE vence<=?", (ahora,))
        if c.execute("SELECT 1 FROM sesiones_api WHERE usuario=?", (usuario,)).fetchone():
            return {"error":"Cuenta o sesión actualmente en uso."}, 409
        c.executemany("DELETE FROM intentos_api WHERE usuario=?", [(k,) for k in claves])
        token = secrets.token_urlsafe(32)
        c.execute("INSERT INTO sesiones_api VALUES (?,?,?)", (huella(token),usuario,ahora+120))
        return {"token":token,"rol":rol}, 200

def identidad(token):
    ahora = time.time()
    with db.obtener_conexion() as c:
        fila = c.execute("SELECT usuario FROM sesiones_api WHERE token=? AND vence>?", (huella(token),ahora)).fetchone()
        if fila:
            c.execute("UPDATE sesiones_api SET vence=? WHERE token=? AND vence>?", (ahora+120,huella(token),ahora))
    return db.obtener_rol_usuario(fila[0]) if fila else None

def salir(token):
    with db.obtener_conexion() as c:
        c.execute("DELETE FROM sesiones_api WHERE token=?", (huella(token),))
