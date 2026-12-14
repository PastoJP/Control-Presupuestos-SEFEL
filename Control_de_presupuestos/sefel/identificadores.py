"""Migración compatible: códigos visibles y únicos, sin modificar referencias."""
from .database import obtener_conexion
TABLAS = {"obras":"OBR", "recursos":"REC", "partidas":"PAR", "presupuestos":"PRE", "cotizaciones":"COT", "gastos":"GAS"}
# Agrega columnas, índices únicos y disparadores a tablas existentes; conserva las claves primarias y rellena códigos históricos faltantes.
def preparar_codigos():
    with obtener_conexion() as c:
        for tabla,prefijo in TABLAS.items():
            # Consultar el esquema para que la migración pueda ejecutarse nuevamente sin duplicar columnas.
            columnas = {r[1] for r in c.execute(f"PRAGMA table_info({tabla})")}
            if "codigo_registro" not in columnas:
                c.execute(f"ALTER TABLE {tabla} ADD COLUMN codigo_registro TEXT")
            c.execute(f"UPDATE {tabla} SET codigo_registro=printf('{prefijo}-%06d',id) WHERE codigo_registro IS NULL")
            # Impedir códigos repetidos mediante un índice único.
            c.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS ux_codigo_{tabla} ON {tabla}(codigo_registro)")
            # Asignar el código automáticamente después de insertar una fila.
            c.execute(f"CREATE TRIGGER IF NOT EXISTS codigo_{tabla} AFTER INSERT ON {tabla} BEGIN UPDATE {tabla} SET codigo_registro=printf('{prefijo}-%06d',NEW.id) WHERE id=NEW.id; END")
        # Cada partida tiene un APU; su código permanece estable al editar recursos.
        if "codigo_apu" not in {r[1] for r in c.execute("PRAGMA table_info(partidas)")}:
            c.execute("ALTER TABLE partidas ADD COLUMN codigo_apu TEXT")
        c.execute("UPDATE partidas SET codigo_apu=printf('APU-%06d',id) WHERE codigo_apu IS NULL")
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_apu_codigo ON partidas(codigo_apu)")
        c.execute("CREATE TRIGGER IF NOT EXISTS codigo_apu_partida AFTER INSERT ON partidas BEGIN UPDATE partidas SET codigo_apu=printf('APU-%06d',NEW.id) WHERE id=NEW.id; END")
# Consulta los identificadores visibles almacenados para el catálogo solicitado.
def obtener_codigos():
    with obtener_conexion() as c:
        return {t:c.execute(f"SELECT id,codigo_registro FROM {t} ORDER BY id DESC").fetchall() for t in TABLAS} | {"apu":c.execute("SELECT id,codigo_apu FROM partidas ORDER BY id DESC").fetchall()}
