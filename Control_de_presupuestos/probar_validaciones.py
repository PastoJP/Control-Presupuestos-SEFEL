import unittest
from copy import deepcopy
from sefel import validaciones as v, database as db, proyecto_guiado as pg
import probar_actualizacion

# Agrupa el estado y las operaciones de Validaciones dentro del módulo probar_validaciones.
class Validaciones(probar_actualizacion.Pruebas):
    # Comprueba el comportamiento de entradas mediante las aserciones de esta prueba.
    def test_entradas(self):
        for x in ('', ' ', 'x'*151, '\x00'):
            with self.subTest(x=x), self.assertRaises(v.ErrorValidacion): v.texto(x,'Nombre')
        for x in (-1,0,'abc','NaN','Infinity',True,10**15):
            with self.subTest(x=x), self.assertRaises(v.ErrorValidacion): v.numero(x,'Cantidad',True)
        self.assertEqual(v.numero('0.5','Cantidad',True),0.5)
    # Comprueba el comportamiento de contacto mediante las aserciones de esta prueba.
    def test_contacto(self):
        for k,x in [('rut_cliente','12345678-0'),('correo_cliente','correo'),('telefono_cliente','123')]:
            with self.assertRaises(v.ErrorValidacion): v.contacto(k,x)
        self.assertEqual(v.contacto('rut_cliente','12.345.678-5'),'12.345.678-5')
    # Comprueba el comportamiento de firma mediante las aserciones de esta prueba.
    def test_firma(self):
        for args in [[0,1,2],[1,1,-2],[1,1,'NaN']]:
            with self.assertRaises(v.ErrorValidacion): v.argumentos(db.agregar_recurso_apu,args,{})
        self.assertEqual(v.argumentos(db.agregar_obra,['  Obra  ',''],{})[0],('Obra',''))
    # Comprueba el comportamiento de rollback mediante las aserciones de esta prueba.
    def test_rollback(self):
        d=dict(obra='Rollback',cliente='Cliente',gg=12,utilidad=15,partidas=[dict(nombre='Partida',unidad='m2',cantidad=2,recursos=[dict(id=999999,cantidad=1)])])
        with db.obtener_conexion() as c: antes=c.execute('SELECT count(*) FROM obras').fetchone()[0]
        with self.assertRaises(ValueError): pg.crear_proyecto_guiado(d)
        with db.obtener_conexion() as c: self.assertEqual(c.execute('SELECT count(*) FROM obras').fetchone()[0],antes)
    # Comprueba el comportamiento de duplicados mediante las aserciones de esta prueba.
    def test_duplicados(self):
        r=dict(nombre='Cemento',categoria='Material',unidad='saco',precio=100,cantidad=1)
        d=dict(obra='Obra',cliente='Cliente',gg=12,utilidad=15,partidas=[dict(nombre='Partida',unidad='m2',cantidad=2,recursos=[r,deepcopy(r)])])
        with self.assertRaises(v.ErrorValidacion): pg.crear_proyecto_guiado(d)
if __name__=='__main__': unittest.main(verbosity=2)
