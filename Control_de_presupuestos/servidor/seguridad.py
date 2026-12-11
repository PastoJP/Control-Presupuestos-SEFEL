# Sesiones revocables y bloqueo persistente, compartidos por los procesos.
import hashlib
import secrets
import time
from sefel import database as db

# Preparamos las tablas de sesiones e intentos de acceso.
def preparar():
    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with db.obtener_conexion() as c:
        c.execute("CREATE TABLE IF NOT EXISTS sesiones_api (token TEXT PRIMARY KEY, usuario TEXT NOT NULL, vence REAL NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS intentos_api (usuario TEXT PRIMARY KEY, intentos INTEGER, vence REAL)")

# Calculamos la huella SHA-256 del token.
def huella(token):
    return hashlib.sha256(token.encode()).hexdigest()

# Validamos las credenciales y administramos los intentos de acceso.
def ingresar(usuario, clave):
    ahora = time.time()
    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with db.obtener_conexion() as c:
        c.execute("BEGIN IMMEDIATE")
        fila = c.execute("SELECT intentos, vence FROM intentos_api WHERE usuario=?", (usuario,)).fetchone()
        intentos = fila[0] if fila and fila[1] > ahora else 0
        if intentos >= 3:
            return {"error": "Acceso bloqueado temporalmente"}, 429
        rol = db.obtener_rol_usuario(usuario)
        # Comprobamos el rol antes de continuar con la operación.
        if not db.verificar_usuario(usuario, clave) or rol not in ("administrador", "gerencia"):
            intentos += 1
            c.execute("INSERT OR REPLACE INTO intentos_api VALUES (?,?,?)", (usuario,intentos,ahora+60))
            return {"error": f"Credenciales incorrectas. Intentos restantes: {3-intentos}"}, 429 if intentos >= 3 else 401
        c.execute("DELETE FROM intentos_api WHERE usuario=?", (usuario,))
        c.execute("DELETE FROM sesiones_api WHERE vence<=?", (ahora,))
        token = secrets.token_urlsafe(32)
        c.execute("INSERT INTO sesiones_api VALUES (?,?,?)", (huella(token),usuario,ahora+28800))
        return {"token":token,"rol":rol}, 200

# Consultamos la sesión vigente y recuperamos el rol del usuario.
def identidad(token):
    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with db.obtener_conexion() as c:
        fila = c.execute("SELECT usuario FROM sesiones_api WHERE token=? AND vence>?", (huella(token),time.time())).fetchone()
    return db.obtener_rol_usuario(fila[0]) if fila else None

# Revocamos la sesión asociada al token.
def salir(token):
    # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
    with db.obtener_conexion() as c:
        c.execute("DELETE FROM sesiones_api WHERE token=?", (huella(token),))
