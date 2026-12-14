import os, tempfile, shutil, unittest
from pathlib import Path
from unittest.mock import patch
from sefel import database as db, cotizaciones, identificadores, migracion_guiada, proyecto_guiado
from servidor import seguridad
# Agrupa el estado y las operaciones de Pruebas dentro del módulo probar_actualizacion.
class Pruebas(unittest.TestCase):
    # Prepara el entorno independiente que se utiliza antes de cada prueba.
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        ruta=Path(self.tmp.name)/'prueba.db'; shutil.copy2(Path(__file__).with_name('sefel.db'),ruta)
        env=patch.dict(os.environ,{'SEFEL_DB_PATH':str(ruta)});env.start();self.addCleanup(env.stop)
        cotizaciones.crear_tablas_cotizaciones(); migracion_guiada.preparar_categorias(); identificadores.preparar_codigos(); seguridad.preparar()
        salt,h=db.generar_hash_contrasena('PruebaTemporal!')
        with db.obtener_conexion() as c:c.execute('INSERT INTO usuarios(usuario,password_hash,salt,rol) VALUES (?,?,?,?)',('prueba_temporal',h,salt,'administrador'))
    # Comprueba el comportamiento de bloqueo mediante las aserciones de esta prueba.
    def test_bloqueo(self):
        with patch.object(seguridad.time,'time',return_value=1000):
            for i in range(3): self.assertEqual(seguridad.ingresar('inexistente'+str(i),'mal','pc')[1],429 if i==2 else 401)
        with patch.object(seguridad.time,'time',return_value=1059): self.assertEqual(seguridad.ingresar('prueba_temporal','PruebaTemporal!','pc')[1],429)
        with patch.object(seguridad.time,'time',return_value=1060): self.assertEqual(seguridad.ingresar('prueba_temporal','PruebaTemporal!','pc')[1],200)
    # Comprueba el comportamiento de sesion mediante las aserciones de esta prueba.
    def test_sesion(self):
        r,status=seguridad.ingresar('prueba_temporal','PruebaTemporal!','pc1');self.assertEqual(status,200)
        self.assertEqual(seguridad.ingresar('prueba_temporal','PruebaTemporal!','pc2')[1],409)
        seguridad.salir(r['token']);self.assertEqual(seguridad.ingresar('prueba_temporal','PruebaTemporal!','pc2')[1],200)
    # Comprueba el comportamiento de flujo mediante las aserciones de esta prueba.
    def test_flujo(self):
        datos=dict(obra='Obra prueba',cliente='Cliente prueba',gg=12,utilidad=15,partidas=[dict(nombre='Partida prueba',unidad='m2',cantidad=2,recursos=[dict(nombre='Recurso prueba',categoria='Transporte especial',unidad='viaje',precio=100,cantidad=3)])])
        r=proyecto_guiado.crear_proyecto_guiado(datos)
        self.assertEqual(cotizaciones.obtener_totales_cotizacion(r['cotizacion'])['costo_directo'],600)
        cotizaciones.cambiar_estado_cotizacion(r['cotizacion'],'Emitido');cotizaciones.cambiar_estado_cotizacion(r['cotizacion'],'Aprobado',r['obra'])
        self.assertEqual(db.obtener_total_presupuesto_obra(r['obra']),600)
        with db.obtener_conexion() as c:
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok');self.assertFalse(c.execute('PRAGMA foreign_key_check').fetchall())
            self.assertEqual(c.execute('SELECT codigo_registro FROM obras WHERE id=?',(r['obra'],)).fetchone()[0],f"OBR-{r['obra']:06d}")
if __name__=='__main__':unittest.main(verbosity=2)
