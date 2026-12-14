# Prueba sobre una copia temporal; no modifica la base del usuario.
import os, tempfile, shutil
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    ruta=Path(tmp)/'prueba.db'
    shutil.copy2(Path(__file__).resolve().parent/'sefel.db',ruta)
    os.environ['SEFEL_DB_PATH']=str(ruta)
    from sefel import database as db
    from sefel.cotizaciones import crear_tablas_cotizaciones
    from sefel.migracion_guiada import preparar_categorias
    from sefel.identificadores import preparar_codigos, obtener_codigos
    crear_tablas_cotizaciones()
    preparar_categorias(); preparar_codigos()
    antes=obtener_codigos()
    preparar_categorias(); preparar_codigos()
    assert antes==obtener_codigos()
    print('Migraciones repetibles: OK')
    db.agregar_recurso('AUTOMATICO','Prueba hito','Categoria especial','unidad especial',100)
    db.agregar_recurso('AUTOMATICO','Prueba hito 2','Categoria especial','unidad especial',200)
    db.agregar_partida('AUTOMATICO','Partida prueba','Descripcion','unidad especial')
    with db.obtener_conexion() as c:
        filas=c.execute("SELECT codigo,codigo_registro FROM recursos WHERE nombre LIKE 'Prueba hito%'").fetchall()
        assert len(filas)==2 and len(set(filas))==2 and all(x.startswith('REC-') and y.startswith('REC-') for x,y in filas)
        assert c.execute("SELECT codigo_apu FROM partidas WHERE nombre='Partida prueba'").fetchone()[0].startswith('APU-')
        assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert not c.execute('PRAGMA foreign_key_check').fetchall()
    print('Codigos, categorias personalizadas e integridad: OK')
