"""Operación transaccional: crea obra, partidas/APU y cotización sin registros parciales."""
from datetime import date
import math
from .database import obtener_conexion
from .validaciones import proyecto, numero as validar_numero

# Reutiliza la validación numérica y comprueba que el resultado sea finito y respete el signo requerido.
def numero(v, positivo=False):
    n=validar_numero(v,"Cantidad o precio",positivo)
    if not math.isfinite(n) or n<0 or (positivo and n==0): raise ValueError('Cantidad o precio inválido')
    return n

# Exige texto no vacío y limita su longitud; devuelve el valor sin espacios exteriores.
def texto(v):
    if not isinstance(v,str) or not v.strip() or len(v)>1000: raise ValueError('Texto inválido')
    return v.strip()

# Valida la solicitud y crea obra, cotización, partidas y recursos dentro de una transacción. Calcula precios desde la base y devuelve los IDs creados; un error revierte las escrituras.
def crear_proyecto_guiado(datos):
    datos=proyecto(datos)
    nombre=texto(datos['obra']); cliente=texto(datos['cliente'])
    partidas=datos['partidas']
    if not partidas or len(partidas)>100: raise ValueError('Seleccione partidas')
    with obtener_conexion() as c:
        # Reservar escritura para que los códigos y las inserciones se calculen en una misma transacción.
        c.execute('BEGIN IMMEDIATE')
        # Insertar la obra y recuperar su ID interno. Los valores se pasan como parámetros SQL.
        obra=c.execute('INSERT INTO obras(nombre,descripcion) VALUES (?,?)',(nombre,datos.get('descripcion',''))).lastrowid
        # Crear una cotización en elaboración con vigencia de siete días e IVA de 19 %.
        cot=c.execute("INSERT INTO cotizaciones(cliente,proyecto,fecha,vigencia,gastos_generales,utilidad,iva,estado) VALUES (?,?,?,?,?,?,19,'En elaboración')",(cliente,nombre,date.today().isoformat(),7,numero(datos['gg']),numero(datos['utilidad']))).lastrowid
        for p in partidas:
            pid=p.get('id')
            if not pid:
                # Los códigos se asignan bajo el mismo bloqueo de escritura.
                n=c.execute('SELECT COALESCE(MAX(id),0)+1 FROM partidas').fetchone()[0]
                while c.execute('SELECT 1 FROM partidas WHERE codigo=?',(f'PAR-{n:06d}',)).fetchone(): n+=1
                pid=c.execute('INSERT INTO partidas(codigo,nombre,descripcion,unidad) VALUES (?,?,?,?)',(f'PAR-{n:06d}',texto(p['nombre']),'',texto(p['unidad']))).lastrowid
                for r in p['recursos']:
                    rid=r.get('id')
                    if not rid:
                        n=c.execute('SELECT COALESCE(MAX(id),0)+1 FROM recursos').fetchone()[0]
                        while c.execute('SELECT 1 FROM recursos WHERE codigo=?',(f'REC-{n:06d}',)).fetchone(): n+=1
                        rid=c.execute('INSERT INTO recursos(codigo,nombre,categoria,unidad,precio_unitario) VALUES (?,?,?,?,?)',(f'REC-{n:06d}',texto(r['nombre']),texto(r['categoria']),texto(r['unidad']),numero(r['precio']))).lastrowid
                    if not c.execute('SELECT 1 FROM recursos WHERE id=? AND activo=1',(rid,)).fetchone(): raise ValueError('Recurso inactivo')
                    c.execute('INSERT INTO apu_detalle(partida_id,recurso_id,cantidad) VALUES (?,?,?)',(pid,rid,numero(r['cantidad'],True)))
            # Calcular el costo unitario con recursos activos desde la base, sin confiar en el precio enviado por el cliente.
            fila=c.execute('SELECT p.codigo,p.nombre,p.unidad,SUM(a.cantidad*r.precio_unitario) FROM partidas p JOIN apu_detalle a ON a.partida_id=p.id JOIN recursos r ON r.id=a.recurso_id WHERE p.id=? AND p.activo=1 GROUP BY p.id HAVING MIN(r.activo)=1',(pid,)).fetchone()
            if not fila: raise ValueError('APU incompleto')
            # Guardar una copia de código, nombre, unidad y precio para conservar el detalle histórico.
            c.execute('INSERT INTO cotizacion_detalle(cotizacion_id,partida_id,codigo,nombre,unidad,cantidad,precio_unitario) VALUES (?,?,?,?,?,?,?)',(cot,pid,*fila[:3],numero(p['cantidad'],True),numero(fila[3])))
        return {'obra':obra,'cotizacion':cot}
