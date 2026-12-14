"""Amplía categorías conservando filas, claves, índices y disparadores existentes."""
import re
from .database import obtener_conexion

# Reconstruye la tabla de recursos para admitir categorías personalizadas, copia filas y restaura índices y disparadores; verifica referencias antes de confirmar.
def preparar_categorias():
    c = obtener_conexion()
    try:
        # Leer la definición existente para modificar únicamente la restricción de categoría.
        sql = c.execute("SELECT sql FROM sqlite_master WHERE name='recursos'").fetchone()[0]
        nuevo = re.sub(r"categoria\s+IN\s*\([^)]*\)", "length(trim(categoria)) BETWEEN 1 AND 100", sql, flags=re.I)
        if nuevo == sql: return
        # Desactivar temporalmente la comprobación en esta conexión para reconstruir la tabla.
        c.execute('PRAGMA foreign_keys=OFF')
        c.execute('BEGIN IMMEDIATE')
        # Conservar las definiciones SQL de índices y disparadores explícitos.
        objetos = c.execute("SELECT sql FROM sqlite_master WHERE tbl_name='recursos' AND type IN ('index','trigger') AND sql IS NOT NULL").fetchall()
        columnas = ','.join(r[1] for r in c.execute('PRAGMA table_info(recursos)'))
        c.execute(re.sub(r'CREATE TABLE\s+recursos', 'CREATE TABLE recursos_nuevo', nuevo, count=1, flags=re.I))
        # Copiar todas las columnas antes de reemplazar la tabla original.
        c.execute(f'INSERT INTO recursos_nuevo ({columnas}) SELECT {columnas} FROM recursos')
        c.execute('DROP TABLE recursos')
        c.execute('ALTER TABLE recursos_nuevo RENAME TO recursos')
        for (objeto,) in objetos: c.execute(objeto)
        # Comprobar las relaciones antes de confirmar; si falla, el cierre revierte la transacción pendiente.
        if c.execute('PRAGMA foreign_key_check').fetchall(): raise RuntimeError('Relaciones inválidas en migración')
        c.commit()
    finally: c.close()
