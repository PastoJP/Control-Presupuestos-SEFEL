"""Acceso central por contraseña, bloqueo persistente, sesión única y usuarios.

Las contraseñas y tokens nunca se almacenan en texto plano.
No se obliga al usuario a cambiar su contraseña.
"""
import hashlib
import hmac
import ipaddress
import math
import re
import secrets
import time

from sefel import database as db
from sefel.validaciones import ErrorValidacion

DURACION_SESION = 120          # Arrendamiento para recuperar una sesión abandonada.
DURACION_INACTIVIDAD = 900     # 15 min sin interacción.
DURACION_ABSOLUTA = 8 * 3600   # Reautenticación al terminar una jornada.
DURACION_DESAFIO = 300
DURACION_BLOQUEO = 60
VENTANA_INTENTOS = 300
MAX_INTENTOS = 3
ROLES = ("administrador", "gerencia")


def preparar():
    """Migración aditiva, conserva cuentas, contraseñas y datos existentes."""
    with db.obtener_conexion() as c:
        c.execute("BEGIN IMMEDIATE")
        presentes = {r[1] for r in c.execute("PRAGMA table_info(usuarios)")}
        nuevos = {
            "activo": "INTEGER NOT NULL DEFAULT 1 CHECK(activo IN (0,1))",
            "debe_cambiar": "INTEGER NOT NULL DEFAULT 0 CHECK(debe_cambiar IN (0,1))",
            "solo_local": "INTEGER NOT NULL DEFAULT 0 CHECK(solo_local IN (0,1))",
        }
        for nombre, definicion in nuevos.items():
            if nombre not in presentes:
                c.execute(f"ALTER TABLE usuarios ADD COLUMN {nombre} {definicion}")
        # No cambiamos contraseñas existentes ni requerimos una nueva.
        # Las credenciales débiles de demostración solo se admiten localmente.
        if "debe_cambiar" not in presentes:
            for u, h, salt in c.execute("SELECT usuario,password_hash,salt FROM usuarios WHERE usuario IN ('admin','gerencia')"):
                if db.verificar_hash_contrasena("123", salt, h):
                    c.execute("UPDATE usuarios SET solo_local=1 WHERE usuario=?", (u,))
        c.execute("""CREATE TABLE IF NOT EXISTS sesiones_api
                  (token TEXT PRIMARY KEY, usuario TEXT NOT NULL, vence REAL NOT NULL)""")
        cols = {r[1] for r in c.execute("PRAGMA table_info(sesiones_api)")}
        if "actividad" not in cols:
            c.execute("ALTER TABLE sesiones_api ADD COLUMN actividad REAL NOT NULL DEFAULT 0")
            c.execute("ALTER TABLE sesiones_api ADD COLUMN creada REAL NOT NULL DEFAULT 0")
            # Invalida tokens de la estructura de sesión anterior.
            c.execute("DELETE FROM sesiones_api")
        c.execute("CREATE INDEX IF NOT EXISTS idx_sesion_usuario ON sesiones_api(usuario)")
        c.execute("CREATE TABLE IF NOT EXISTS intentos_api (usuario TEXT PRIMARY KEY, intentos INTEGER, vence REAL)")
        c.execute("""CREATE TABLE IF NOT EXISTS desafios_api(
                  token TEXT PRIMARY KEY, usuario TEXT NOT NULL, origen TEXT NOT NULL,
                  accion TEXT NOT NULL, vence REAL NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS eventos_seguridad(
                  id INTEGER PRIMARY KEY AUTOINCREMENT, fecha REAL NOT NULL,
                  usuario TEXT NOT NULL, evento TEXT NOT NULL, origen TEXT NOT NULL)""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_evento_fecha ON eventos_seguridad(fecha)")
        # Actualización única desde la versión con autenticador: conservar
        # hashes, roles, obras y datos; borrar únicamente secretos en desuso.
        c.execute("CREATE TABLE IF NOT EXISTS seguridad_migraciones(nombre TEXT PRIMARY KEY)")
        if not c.execute("SELECT 1 FROM seguridad_migraciones WHERE nombre='acceso_por_clave_311'").fetchone():
            if "mfa_secreto" in presentes:
                c.execute("UPDATE usuarios SET mfa_secreto=NULL")
            if "mfa_ultimo" in presentes:
                c.execute("UPDATE usuarios SET mfa_ultimo=-1")
            # Si el usuario cambió su contraseña y abandonó el alta anterior,
            # ya no debe quedarse restringido al PC servidor.
            c.execute("UPDATE usuarios SET solo_local=0 WHERE debe_cambiar=0")
            c.execute("DELETE FROM desafios_api")
            c.execute("DELETE FROM sesiones_api")
            c.execute("INSERT INTO seguridad_migraciones VALUES ('acceso_por_clave_311')")
        # Migración única: libera los cambios iniciales pendientes, sin tocar
        # salt ni hash. Las contraseñas de demostración permanecen locales.
        if not c.execute("SELECT 1 FROM seguridad_migraciones WHERE nombre='clave_estable_312'").fetchone():
            c.execute("UPDATE usuarios SET debe_cambiar=0, solo_local=0")
            for u, h, salt in c.execute("SELECT usuario,password_hash,salt FROM usuarios"):
                if db.verificar_hash_contrasena("123", salt, h):
                    c.execute("UPDATE usuarios SET solo_local=1 WHERE usuario=?", (u,))
            c.execute("DELETE FROM desafios_api")
            c.execute("INSERT INTO seguridad_migraciones VALUES ('clave_estable_312')")
        limpiar(c, time.time())


def limpiar(c, ahora):
    """Retira sesiones, desafíos e intentos vencidos y limita la retención de eventos."""
    c.execute("DELETE FROM sesiones_api WHERE vence<=? OR actividad<=? OR creada<=?",
              (ahora, ahora-DURACION_INACTIVIDAD, ahora-DURACION_ABSOLUTA))
    c.execute("DELETE FROM intentos_api WHERE vence<=?", (ahora,))
    c.execute("DELETE FROM desafios_api WHERE vence<=?", (ahora,))
    # Auditoría limitada y sin datos de formularios ni credenciales.
    c.execute("DELETE FROM eventos_seguridad WHERE fecha<?", (ahora-90*86400,))


def huella(token):
    """Genera el resumen del token; en la base no se almacena su valor de acceso en texto claro."""
    return hashlib.sha256(token.encode()).hexdigest()


def token_valido(token):
    """Comprueba tipo, longitud y caracteres antes de consultar un token."""
    return isinstance(token,str) and 32 <= len(token) <= 128 and token.isascii()


def auditar(c, usuario, evento, origen="local"):
    # En intentos sin autenticación no se almacena texto ingresado por el atacante.
    """Registra fecha, usuario, operación y origen sin guardar contraseñas ni cuerpos de datos."""
    c.execute("INSERT INTO eventos_seguridad(fecha,usuario,evento,origen) VALUES (?,?,?,?)",
              (time.time(), usuario, evento, origen[:100]))


def evento(usuario, accion, origen="local"):
    """Abre una conexión propia para registrar un evento de auditoría."""
    with db.obtener_conexion() as c:
        auditar(c, usuario, accion, origen)


def respuesta_intentos(intentos, segundos=0):
    """Se conserva la presentación aprobada de los tres intentos."""
    intentos = min(MAX_INTENTOS, intentos)
    restantes = MAX_INTENTOS - intentos
    progreso = f"Intento {intentos} de {MAX_INTENTOS}."
    if segundos:
        mensaje = f"{progreso} Acceso bloqueado. Espere {segundos} segundos."
    else:
        aviso = "Queda 1 intento." if restantes == 1 else f"Quedan {restantes} intentos."
        mensaje = "Usuario o contraseña incorrectos." + f"\n{progreso} {aviso}"
    return {"error":mensaje, "intentos":intentos, "max_intentos":MAX_INTENTOS,
            "intentos_restantes":restantes, "segundos_bloqueo":segundos}


def contadores(c, usuario, origen, ahora):
    """Consulta los límites persistentes de intentos por cuenta y origen."""
    claves = ("cuenta:" + usuario.casefold(), "origen:" + origen)
    filas = [c.execute("SELECT intentos,vence FROM intentos_api WHERE usuario=?", (k,)).fetchone()
             for k in claves]
    espera = max([f[1]-ahora for f in filas if f and f[0]>=MAX_INTENTOS] or [0])
    return claves, filas, max(0,math.ceil(espera))


def fallo(c, claves, filas, origen):
    """Actualiza los contadores y devuelve el inicio de sesión rechazado o bloqueado."""
    ahora = time.time()
    intentos = 0
    for k,f in zip(claves,filas):
        n = min(MAX_INTENTOS, (f[0] if f and f[1]>ahora else 0)+1)
        intentos = max(intentos,n)
        c.execute("INSERT OR REPLACE INTO intentos_api VALUES (?,?,?)",
                  (k,n,ahora+(DURACION_BLOQUEO if n>=MAX_INTENTOS else VENTANA_INTENTOS)))
    bloqueado = intentos>=MAX_INTENTOS
    auditar(c, "(sin autenticar)", "Bloqueo de acceso" if bloqueado else
            "Credenciales rechazadas", origen)
    return respuesta_intentos(intentos,DURACION_BLOQUEO if bloqueado else 0),429 if bloqueado else 401


def validar_clave(clave, usuario=""):
    """Comprueba requisitos para claves nuevas sin imponer cambios periódicos a cuentas existentes."""
    if (not isinstance(clave,str) or not 15<=len(clave)<=128 or not clave.strip()
            or not clave.isprintable() or clave.casefold()==usuario.casefold()
            or len(set(clave))<4 or re.search(r"[\ud800-\udfff]",clave)):
        raise ErrorValidacion("Use una contraseña de 15 a 128 caracteres; prefiera una frase larga y única.")
    # No se anuncian contraseñas de ejemplo como válidas para producción.
    if clave.casefold() in {"123456789012345", "passwordpassword", "contraseñacontraseña"}:
        raise ErrorValidacion("La contraseña es demasiado predecible.")
    return clave


def datos_usuario(c, usuario):
    """Consulta la información necesaria para verificar el acceso de una cuenta."""
    return c.execute("""SELECT usuario,password_hash,salt,rol,activo,debe_cambiar,solo_local FROM usuarios WHERE usuario=?""",(usuario,)).fetchone()


def es_local(origen):
    """Distingue una conexión de la propia máquina de un acceso remoto."""
    try:
        return ipaddress.ip_address(origen).is_loopback
    except ValueError:
        return origen=="local"


def finalizar(c, fila, origen, ahora, claves):
    """Borra intentos superados, crea un token aleatorio, registra su resumen y devuelve el rol."""
    usuario,_,_,rol,*_ = fila
    c.executemany("DELETE FROM intentos_api WHERE usuario=?", [(k,) for k in claves])
    c.execute("DELETE FROM desafios_api WHERE usuario=?", (usuario,))
    token=secrets.token_urlsafe(32)
    c.execute("INSERT INTO sesiones_api(token,usuario,vence,actividad,creada) VALUES (?,?,?,?,?)",
              (huella(token),usuario,ahora+DURACION_SESION,ahora,ahora))
    auditar(c,usuario,"Inicio de sesión",origen)
    return {"token":token,"rol":rol},200


def ingresar(usuario, clave, origen="local"):
    """Valida credenciales y concede una única sesión por cuenta."""
    with db.obtener_conexion() as c:
        c.execute("BEGIN IMMEDIATE")
        ahora=time.time()
        limpiar(c,ahora)
        claves,filas,espera=contadores(c,usuario,origen,ahora)
        if espera:
            return respuesta_intentos(MAX_INTENTOS,espera),429
        fila=datos_usuario(c,usuario)
        if fila:
            valido=db.verificar_hash_contrasena(clave,fila[2],fila[1])
        else:
            db.generar_hash_contrasena(clave)
            valido=False
        if not valido or fila[3] not in ROLES or not fila[4]:
            return fallo(c,claves,filas,origen)
        if fila[6] and not es_local(origen):
            return {"error":"Por seguridad, la contraseña de demostración solo permite acceso en el PC servidor. Para acceso remoto, establezca voluntariamente una contraseña segura."},403
        ahora=time.time()
        if c.execute("SELECT 1 FROM sesiones_api WHERE usuario=? AND vence>?",(usuario,ahora)).fetchone():
            return {"error":"Cuenta o sesión actualmente en uso."},409
        return finalizar(c,fila,origen,ahora,claves)


def completar_acceso(ticket, datos, origen):
    """Los tickets de cambio obligatorio ya no se emiten ni se aceptan."""
    return {"error":"El cambio obligatorio se eliminó. Inicie sesión nuevamente."},401


def cancelar_acceso(ticket, origen):
    """Invalida un desafío heredado si el token y origen coinciden."""
    if token_valido(ticket):
        with db.obtener_conexion() as c:
            c.execute("DELETE FROM desafios_api WHERE token=? AND origen=?",(huella(ticket),origen))


def identidad_actual(token, actividad=True):
    """La revisión automática renueva presencia, no inactividad de usuario."""
    if not token_valido(token):
        return None
    with db.obtener_conexion() as c:
        c.execute("BEGIN IMMEDIATE")
        ahora=time.time()
        clave=huella(token)
        fila=c.execute("""SELECT u.usuario,u.rol FROM sesiones_api s JOIN usuarios u
                          ON u.usuario=s.usuario WHERE s.token=? AND s.vence>?
                          AND s.actividad>? AND s.creada>? AND u.activo=1""",
                       (clave,ahora,ahora-DURACION_INACTIVIDAD,ahora-DURACION_ABSOLUTA)).fetchone()
        if fila and fila[1] in ROLES:
            c.execute("UPDATE sesiones_api SET vence=?,actividad=CASE WHEN ? THEN ? ELSE actividad END WHERE token=?",
                      (ahora+DURACION_SESION,int(actividad is True),ahora,clave))
            return fila
        c.execute("DELETE FROM sesiones_api WHERE token=?",(clave,))
        return None


def identidad(token, actividad=True):
    """Devuelve el rol de una sesión todavía válida o ninguno."""
    fila=identidad_actual(token,actividad)
    return fila[1] if fila else None


def salir(token):
    """Revoca la sesión del token y registra el cierre cuando corresponde."""
    if token_valido(token):
        with db.obtener_conexion() as c:
            fila=c.execute("SELECT usuario FROM sesiones_api WHERE token=?",(huella(token),)).fetchone()
            c.execute("DELETE FROM sesiones_api WHERE token=?",(huella(token),))
            if fila:
                auditar(c,fila[0],"Cierre de sesión")


def exigir_admin(c, actor):
    # Defensa adicional a la autorización de la API, incluso en pruebas directas.
    """Comprueba el rol real en la base antes de autorizar tareas administrativas."""
    fila=datos_usuario(c,actor)
    if not fila or fila[3]!="administrador" or not fila[4]:
        raise ErrorValidacion("Se requieren permisos de Administración.")


def listar_usuarios(actor):
    """Entrega información administrativa de cuentas sin entregar contraseñas ni hashes."""
    with db.obtener_conexion() as c:
        exigir_admin(c,actor)
        return c.execute("""SELECT usuario,rol,activo,debe_cambiar
                            FROM usuarios ORDER BY usuario""").fetchall()


def crear_cuenta(actor, usuario, clave, rol):
    """Valida la nueva cuenta y almacena el hash de la contraseña con su rol."""
    if not isinstance(usuario,str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{3,40}",usuario):
        raise ErrorValidacion("Usuario: 3 a 40 caracteres; letras, números, punto, guion o guion bajo.")
    usuario=usuario.lower()
    if rol not in ROLES:
        raise ErrorValidacion("Seleccione un perfil válido.")
    validar_clave(clave,usuario)
    salt,h=db.generar_hash_contrasena(clave)
    with db.obtener_conexion() as c:
        c.execute("BEGIN IMMEDIATE")
        exigir_admin(c,actor)
        if c.execute("SELECT 1 FROM usuarios WHERE lower(usuario)=?",(usuario,)).fetchone():
            raise ErrorValidacion("Ese usuario ya existe.")
        c.execute("INSERT INTO usuarios(usuario,password_hash,salt,rol,debe_cambiar) VALUES (?,?,?,?,0)",
                  (usuario,h,salt,rol))
        auditar(c,actor,"Cuenta creada: "+usuario)
    return True


def cambiar_estado_cuenta(actor, usuario, activo):
    """Actualiza disponibilidad de una cuenta y revoca sesiones cuando corresponde."""
    if type(activo) is not bool or not isinstance(usuario,str):
        raise ErrorValidacion("Estado de cuenta inválido.")
    with db.obtener_conexion() as c:
        c.execute("BEGIN IMMEDIATE")
        exigir_admin(c,actor)
        if actor==usuario:
            raise ErrorValidacion("No puede deshabilitar su propia cuenta.")
        if not datos_usuario(c,usuario):
            raise ErrorValidacion("Cuenta no encontrada.")
        c.execute("UPDATE usuarios SET activo=? WHERE usuario=?",(int(activo),usuario))
        c.execute("DELETE FROM sesiones_api WHERE usuario=?",(usuario,))
        c.execute("DELETE FROM desafios_api WHERE usuario=?",(usuario,))
        auditar(c,actor,("Cuenta habilitada: " if activo else "Cuenta deshabilitada: ")+usuario)
    return True


def asignar_clave_temporal(actor, usuario, clave):
    """Permite que un administrador restablezca una clave, sin forzar una rotación al entrar."""
    if not isinstance(usuario,str) or actor==usuario:
        raise ErrorValidacion("Use la opción de cambiar su propia contraseña.")
    validar_clave(clave,usuario)
    salt,h=db.generar_hash_contrasena(clave)
    with db.obtener_conexion() as c:
        c.execute("BEGIN IMMEDIATE")
        exigir_admin(c,actor)
        if c.execute("UPDATE usuarios SET password_hash=?,salt=?,debe_cambiar=0,solo_local=0 WHERE usuario=?",
                     (h,salt,usuario)).rowcount!=1:
            raise ErrorValidacion("Cuenta no encontrada.")
        c.execute("DELETE FROM sesiones_api WHERE usuario=?",(usuario,))
        c.execute("DELETE FROM desafios_api WHERE usuario=?",(usuario,))
        auditar(c,actor,"Contraseña restablecida: "+usuario)
    return True


def cambiar_mi_clave(actor, anterior, nueva):
    """Verifica la contraseña actual y aplica un cambio voluntario de forma segura."""
    validar_clave(nueva,actor)
    if not isinstance(anterior,str) or len(anterior)>1024:
        raise ErrorValidacion("Contraseña actual incorrecta.")
    with db.obtener_conexion() as c:
        c.execute("BEGIN IMMEDIATE")
        fila=datos_usuario(c,actor)
        if not fila or not db.verificar_hash_contrasena(anterior,fila[2],fila[1]):
            raise ErrorValidacion("Contraseña actual incorrecta.")
        if hmac.compare_digest(anterior.encode(),nueva.encode()):
            raise ErrorValidacion("La nueva contraseña debe ser diferente.")
        salt,h=db.generar_hash_contrasena(nueva)
        c.execute("UPDATE usuarios SET password_hash=?,salt=?,debe_cambiar=0,solo_local=0 WHERE usuario=?",(h,salt,actor))
        c.execute("DELETE FROM sesiones_api WHERE usuario=?",(actor,))
        c.execute("DELETE FROM desafios_api WHERE usuario=?",(actor,))
        auditar(c,actor,"Contraseña actualizada")
    return True


def listar_eventos(actor):
    """Devuelve los eventos de auditoría a un administrador autorizado."""
    with db.obtener_conexion() as c:
        exigir_admin(c,actor)
        return c.execute("SELECT fecha,usuario,evento,origen FROM eventos_seguridad ORDER BY id DESC LIMIT 200").fetchall()
