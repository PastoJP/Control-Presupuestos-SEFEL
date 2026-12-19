"""Operación transaccional: crea obra, partidas/APU y cotización sin registros parciales."""
from datetime import date
import math
from .database import obtener_conexion
from .validaciones import proyecto, numero as validar_numero, resultado_monetario

def numero(v, positivo=False):
    """Aplica validación numérica común a valores del borrador."""
    n=validar_numero(v,"Cantidad o precio",positivo)
    if not math.isfinite(n) or n<0 or (positivo and n==0): raise ValueError('Cantidad o precio inválido')
    return n

def texto(v):
    """Valida el texto de entrada antes de utilizarlo en el flujo guiado."""
    if not isinstance(v,str) or not v.strip() or len(v)>1000: raise ValueError('Texto inválido')
    return v.strip()

def crear_proyecto_guiado(datos,solicitud_id=None):
    """Valida el borrador y guarda obra, partidas, recursos, APU y cotización en una transacción única."""
    datos=proyecto(datos)
    nombre=texto(datos['obra']); cliente=texto(datos['cliente'])
    partidas=datos['partidas']
    if not partidas or len(partidas)>100: raise ValueError('Seleccione partidas')
    with obtener_conexion() as c:
        c.execute('BEGIN IMMEDIATE')
        from .idempotencia import recuperar, registrar
        anterior=recuperar(c,solicitud_id,'crear_proyecto_guiado',datos)
        if anterior is not None:return anterior
        obra=c.execute('INSERT INTO obras(nombre,descripcion) VALUES (?,?)',(nombre,datos.get('descripcion',''))).lastrowid
        cot=c.execute("INSERT INTO cotizaciones(cliente,proyecto,fecha,vigencia,gastos_generales,utilidad,iva,estado) VALUES (?,?,?,?,?,?,19,'En elaboración')",(cliente,nombre,date.today().isoformat(),7,numero(datos['gg']),numero(datos['utilidad']))).lastrowid
        for p in partidas:
            pid=p.get('id')
            if not pid:
                # Los códigos se asignan bajo el mismo bloqueo de escritura.
                n=c.execute("SELECT MAX(COALESCE((SELECT seq FROM sqlite_sequence WHERE name='partidas'),0),COALESCE(MAX(id),0))+1 FROM partidas").fetchone()[0]
                while c.execute('SELECT 1 FROM partidas WHERE codigo=?',(f'PAR-{n:06d}',)).fetchone(): n+=1
                pid=c.execute('INSERT INTO partidas(codigo,nombre,descripcion,unidad) VALUES (?,?,?,?)',(f'PAR-{n:06d}',texto(p['nombre']),'',texto(p['unidad']))).lastrowid
                for r in p['recursos']:
                    rid=r.get('id')
                    if not rid:
                        n=c.execute("SELECT MAX(COALESCE((SELECT seq FROM sqlite_sequence WHERE name='recursos'),0),COALESCE(MAX(id),0))+1 FROM recursos").fetchone()[0]
                        while c.execute('SELECT 1 FROM recursos WHERE codigo=?',(f'REC-{n:06d}',)).fetchone(): n+=1
                        rid=c.execute('INSERT INTO recursos(codigo,nombre,categoria,unidad,precio_unitario) VALUES (?,?,?,?,?)',(f'REC-{n:06d}',texto(r['nombre']),texto(r['categoria']),texto(r['unidad']),numero(r['precio']))).lastrowid
                    if not c.execute('SELECT 1 FROM recursos WHERE id=? AND activo=1',(rid,)).fetchone(): raise ValueError('Recurso inactivo')
                    c.execute('INSERT INTO apu_detalle(partida_id,recurso_id,cantidad) VALUES (?,?,?)',(pid,rid,numero(r['cantidad'],True)))
            fila=c.execute('SELECT p.codigo,p.nombre,p.unidad,SUM(a.cantidad*r.precio_unitario) FROM partidas p JOIN apu_detalle a ON a.partida_id=p.id JOIN recursos r ON r.id=a.recurso_id WHERE p.id=? AND p.activo=1 GROUP BY p.id HAVING MIN(r.activo)=1',(pid,)).fetchone()
            if not fila: raise ValueError('APU incompleto')
            resultado_monetario(numero(p['cantidad'],True)*numero(fila[3]),"Subtotal de partida")
            c.execute('INSERT INTO cotizacion_detalle(cotizacion_id,partida_id,codigo,nombre,unidad,cantidad,precio_unitario) VALUES (?,?,?,?,?,?,?)',(cot,pid,*fila[:3],numero(p['cantidad'],True),numero(fila[3])))
        directo=c.execute('SELECT SUM(cantidad*precio_unitario) FROM cotizacion_detalle WHERE cotizacion_id=?',(cot,)).fetchone()[0]
        resultado_monetario(directo*(1+(datos['gg']+datos['utilidad'])/100)*1.19,'Total cotización')
        return registrar(c,solicitud_id,'crear_proyecto_guiado',datos,{'obra':obra,'cotizacion':cot})
