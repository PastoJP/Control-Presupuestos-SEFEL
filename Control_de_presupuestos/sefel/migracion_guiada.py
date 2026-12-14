"""Amplía categorías conservando filas, claves, índices y disparadores existentes."""
import re
from .database import obtener_conexion

def preparar_categorias():
    c = obtener_conexion()
    try:
        sql = c.execute("SELECT sql FROM sqlite_master WHERE name='recursos'").fetchone()[0]
        nuevo = re.sub(r"categoria\s+IN\s*\([^)]*\)", "length(trim(categoria)) BETWEEN 1 AND 100", sql, flags=re.I)
        if nuevo == sql: return
        c.execute('PRAGMA foreign_keys=OFF')
        c.execute('BEGIN IMMEDIATE')
        objetos = c.execute("SELECT sql FROM sqlite_master WHERE tbl_name='recursos' AND type IN ('index','trigger') AND sql IS NOT NULL").fetchall()
        columnas = ','.join(r[1] for r in c.execute('PRAGMA table_info(recursos)'))
        c.execute(re.sub(r'CREATE TABLE\s+recursos', 'CREATE TABLE recursos_nuevo', nuevo, count=1, flags=re.I))
        c.execute(f'INSERT INTO recursos_nuevo ({columnas}) SELECT {columnas} FROM recursos')
        c.execute('DROP TABLE recursos')
        c.execute('ALTER TABLE recursos_nuevo RENAME TO recursos')
        for (objeto,) in objetos: c.execute(objeto)
        if c.execute('PRAGMA foreign_key_check').fetchall(): raise RuntimeError('Relaciones inválidas en migración')
        c.commit()
    finally: c.close()
