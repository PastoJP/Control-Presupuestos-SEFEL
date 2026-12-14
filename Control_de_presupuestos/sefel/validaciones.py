"""Reglas compartidas por interfaz y servidor. No se confía en el cliente."""
import inspect
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

# Excepción específica para comunicar errores de entrada sin exponer detalles internos.
class ErrorValidacion(ValueError):
    pass

# Normaliza espacios y comprueba tipo, longitud y caracteres de control; devuelve el texto limpio.
def texto(valor, campo, limite=150, opcional=False):
    if not isinstance(valor,str): raise ErrorValidacion(f'{campo}: debe ser texto.')
    # Quitar espacios exteriores evita aceptar campos obligatorios compuestos solo por espacios.
    valor=valor.strip()
    if (not valor and not opcional) or len(valor)>limite or any(ord(c)<32 and c not in '\n\t' for c in valor):
        raise ErrorValidacion(f'{campo}: ingrese texto válido de hasta {limite} caracteres.')
    return valor

# Convierte mediante Decimal para detectar valores no finitos y fuera de rango; devuelve float para compatibilidad con el código existente.
def numero(valor,campo,positivo=False,maximo=10**12):
    try:
        if isinstance(valor,bool): raise ValueError()
        # Convertir desde texto evita depender directamente de la representación binaria del float.
        n=Decimal(str(valor))
        if not n.is_finite() or n<0 or n>maximo or (positivo and n<Decimal('0.000001')): raise ValueError()
        return float(n)
    except (InvalidOperation,ValueError,TypeError):
        raise ErrorValidacion(f'{campo}: ingrese un número válido entre {"0,000001" if positivo else "0"} y {maximo}.') from None

# Exige un entero positivo dentro del rango de SQLite; no acepta booleanos.
def identificador(v,campo):
    if type(v) is not int or not 0<v<2**63: raise ErrorValidacion(f'{campo}: identificador inválido.')
    return v

# Valida los datos opcionales de contacto; el RUT usa módulo 11 y el correo y teléfono usan expresiones regulares.
def contacto(k,v):
    v=texto(v,k,250,True)
    if not v:return v
    if k=='rut_cliente':
        s=v.replace('.','').replace('-','').upper()
        if not re.fullmatch(r'\d{1,8}[0-9K]',s): raise ErrorValidacion('RUT inválido.')
        # Aplicar los factores 2 a 7 desde la derecha y obtener el dígito verificador chileno.
        d=11-sum(int(x)*(2+i%6) for i,x in enumerate(reversed(s[:-1])))%11
        if s[-1]!=('0' if d==11 else 'K' if d==10 else str(d)): raise ErrorValidacion('RUT: dígito verificador incorrecto.')
    if k=='correo_cliente' and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',v): raise ErrorValidacion('Correo electrónico inválido.')
    if k=='telefono_cliente' and (not re.fullmatch(r'\+?[\d ()-]+',v) or not 8<=sum(x.isdigit() for x in v)<=15): raise ErrorValidacion('Teléfono inválido.')
    return v

# Valida la estructura anidada del asistente, normaliza sus campos y detecta partidas y recursos repetidos antes de escribir.
def proyecto(d):
    if not isinstance(d,dict): raise ErrorValidacion('Proyecto inválido.')
    for k in ('obra','cliente'): d[k]=texto(d.get(k),k)
    d['descripcion']=texto(d.get('descripcion',''),'Descripción',1000,True)
    for k in ('gg','utilidad'): d[k]=numero(d.get(k),k,maximo=1000)
    ps=d.get('partidas')
    if not isinstance(ps,list) or not 1<=len(ps)<=100: raise ErrorValidacion('Seleccione entre 1 y 100 partidas.')
    # Registrar claves normalizadas para detectar partidas repetidas dentro de esta solicitud.
    vistos=set()
    for p in ps:
        if not isinstance(p,dict): raise ErrorValidacion('Partida inválida.')
        p['cantidad']=numero(p.get('cantidad'),'Cantidad',True,10**9)
        if p.get('id') is not None: clave=('id',identificador(p['id'],'Partida'))
        else:
            p['nombre']=texto(p.get('nombre'),'Partida'); p['unidad']=texto(p.get('unidad'),'Unidad',50)
            clave=('nombre',p['nombre'].casefold(),p['unidad'].casefold())
            rs=p.get('recursos')
            if not isinstance(rs,list) or not 1<=len(rs)<=200: raise ErrorValidacion('Cada APU requiere entre 1 y 200 recursos.')
            # El conjunto pertenece a un solo APU: un recurso puede aparecer en otras partidas.
            usados=set()
            for r in rs:
                if not isinstance(r,dict): raise ErrorValidacion('Recurso inválido.')
                r['cantidad']=numero(r.get('cantidad'),'Consumo',True,10**9)
                if r.get('id') is not None: rk=('id',identificador(r['id'],'Recurso'))
                else:
                    for k,l in [('nombre',150),('categoria',100),('unidad',50)]: r[k]=texto(r.get(k),k,l)
                    r['precio']=numero(r.get('precio'),'Precio')
                    rk=('nombre',r['nombre'].casefold(),r['unidad'].casefold())
                if rk in usados: raise ErrorValidacion('Recurso repetido en el APU.')
                usados.add(rk)
        if clave in vistos: raise ErrorValidacion('Partida repetida en el proyecto.')
        vistos.add(clave)
    return d

# Vincula argumentos a la firma real de la operación y aplica reglas según el nombre del parámetro. Devuelve argumentos posicionales y nombrados.
def argumentos(funcion,args,kwargs):
    """Valida firmas y tipos antes de ejecutar una operación autorizada."""
    if not isinstance(args,list) or not isinstance(kwargs,dict): raise ErrorValidacion('Argumentos inválidos.')
    # La firma real rechaza argumentos faltantes, adicionales o duplicados antes de ejecutar la función.
    b=inspect.signature(funcion).bind(*args,**kwargs); b.apply_defaults()
    for k,v in list(b.arguments.items()):
        if v is None and k in ('obra_id','rut_cliente','direccion_cliente','telefono_cliente','correo_cliente','consideraciones'): continue
        if k.endswith('_id'): b.arguments[k]=identificador(v,k)
        elif k in ('nombre','cliente','proyecto','partida','concepto','unidad','categoria','codigo','descripcion','direccion_cliente','consideraciones','texto'):
            b.arguments[k]=texto(v,k,{'descripcion':1000,'consideraciones':2000,'direccion_cliente':250,'unidad':50,'categoria':100,'codigo':80}.get(k,150),k in ('descripcion','consideraciones','direccion_cliente','texto','codigo'))
        elif k in ('rut_cliente','correo_cliente','telefono_cliente'): b.arguments[k]=contacto(k,v)
        elif k in ('cantidad','monto','precio_unitario','gastos_generales','utilidad'):
            b.arguments[k]=numero(v,k,k=='cantidad',1000 if k in ('gastos_generales','utilidad') else 10**9 if k=='cantidad' else 10**12)
        elif k=='vigencia':
            n=numero(v,k,True,3650)
            if not n.is_integer(): raise ErrorValidacion('Vigencia: ingrese días enteros.')
            b.arguments[k]=int(n)
        elif k=='fecha':
            v=texto(v,k,10)
            try: f=datetime.strptime(v,'%d-%m-%Y')
            except ValueError: raise ErrorValidacion('Fecha inválida: use DD-MM-AAAA.') from None
            if f.year<2000: raise ErrorValidacion('Fecha anterior al año 2000.')
        elif k=='datos': b.arguments[k]=proyecto(v)
    return b.args,b.kwargs
