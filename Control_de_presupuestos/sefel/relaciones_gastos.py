"""Relaciones persistentes para gastos y comparación de partidas históricas."""
from .validaciones import clave_texto, ErrorValidacion

def preparar(c):
    """Migra gastos anteriores, añade su vínculo opcional y versión de edición sin alterar precios."""
    columnas={r[1] for r in c.execute("PRAGMA table_info(gastos)")}
    for nombre,definicion in (
        ("partida_id","INTEGER REFERENCES partidas(id) ON DELETE RESTRICT"),
        ("revision_gasto","INTEGER NOT NULL DEFAULT 0"),
    ):
        if nombre not in columnas:c.execute(f"ALTER TABLE gastos ADD COLUMN {nombre} {definicion}")
    c.execute("CREATE INDEX IF NOT EXISTS idx_gasto_partida ON gastos(obra_id,partida_id)")
    # No se modifican las descripciones ni precios históricos. Solo se enlazan
    # los gastos anteriores cuando el nombre identifica exactamente una partida.
    for gasto,obra,nombre in c.execute("SELECT id,obra_id,partida FROM gastos WHERE partida_id IS NULL").fetchall():
        candidatos={p[0] for p in c.execute("SELECT partida_id,partida FROM presupuestos WHERE obra_id=? AND partida_id IS NOT NULL",(obra,)) if clave_texto(p[1])==clave_texto(nombre)}
        if len(candidatos)==1:c.execute("UPDATE gastos SET partida_id=? WHERE id=?",(candidatos.pop(),gasto))

def opciones(c,obra):
    """Obtiene partidas presupuestadas de la obra, agrupadas por identificador o texto histórico."""
    grupos={}
    for pid,codigo,nombre in c.execute("SELECT partida_id,codigo_partida,partida FROM presupuestos WHERE obra_id=? ORDER BY id",(obra,)):
        clave=("id",pid) if pid is not None else ("texto",clave_texto(nombre))
        grupos.setdefault(clave,(pid,codigo or "",nombre))
    return list(grupos.values())

def resolver(c,obra,nombre,pid=None):
    """Comprueba existencia y pertenencia de la partida; admite gastos no presupuestados explícitos."""
    if not c.execute("SELECT 1 FROM obras WHERE id=?",(obra,)).fetchone():
        raise ErrorValidacion("La obra seleccionada ya no existe.")
    opciones_obra=opciones(c,obra)
    if pid is not None:
        coinciden=[p for p in opciones_obra if p[0]==pid]
        if not coinciden:raise ErrorValidacion("La partida seleccionada no pertenece al presupuesto de esta obra.")
        return coinciden[0][2],pid
    coinciden=[p for p in opciones_obra if clave_texto(p[2])==clave_texto(nombre)]
    if len(coinciden)>1:raise ErrorValidacion("Hay partidas con el mismo nombre. Seleccione una por su código.")
    if coinciden:return coinciden[0][2],coinciden[0][0]
    return nombre,None  # Gasto fuera de presupuesto: válido, visible por separado.

def comparar(c,obra):
    """Agrupa presupuesto y gastos por identificador estable, usando texto normalizado en registros heredados."""
    presupuestos=c.execute("SELECT partida_id,codigo_partida,partida,monto FROM presupuestos WHERE obra_id=? ORDER BY id",(obra,)).fetchall()
    gastos=c.execute("SELECT partida_id,partida,monto FROM gastos WHERE obra_id=? ORDER BY id",(obra,)).fetchall()
    grupos={}; indices={}
    for pid,codigo,nombre,monto in presupuestos:
        clave=("id",pid) if pid is not None else ("texto",clave_texto(nombre))
        fila=grupos.setdefault(clave,[nombre,0.0,0.0,codigo or ""])
        fila[1]+=monto;indices.setdefault(clave_texto(nombre),set()).add(clave)
    for pid,nombre,monto in gastos:
        candidatos=indices.get(clave_texto(nombre),set())
        clave=("id",pid) if pid is not None else (next(iter(candidatos)) if len(candidatos)==1 else ("texto",clave_texto(nombre)))
        fila=grupos.setdefault(clave,[nombre,0.0,0.0,""]);fila[2]+=monto
    # No confundir partidas distintas con igual nombre; se distingue por código.
    repetidos={}
    for fila in grupos.values():repetidos[clave_texto(fila[0])]=repetidos.get(clave_texto(fila[0]),0)+1
    salida=[]
    for nombre,presupuesto,gasto,codigo in grupos.values():
        if repetidos[clave_texto(nombre)]>1:nombre+=(f" [{codigo}]" if codigo else " [sin vínculo]")
        salida.append((nombre,presupuesto,gasto))
    return sorted(salida,key=lambda fila:clave_texto(fila[0]))
