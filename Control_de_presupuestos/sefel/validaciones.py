"""Reglas compartidas por interfaz y servidor. No se confía en el cliente."""
import inspect
import re
import unicodedata
from datetime import datetime, date
from decimal import Decimal, InvalidOperation

class ErrorValidacion(ValueError):
    pass

def texto(valor, campo, limite=150, opcional=False, multilinea=False):
    """Normaliza caracteres equivalentes y rechaza controles e invisibles."""
    if not isinstance(valor,str): raise ErrorValidacion(f'{campo}: debe ser texto.')
    valor=unicodedata.normalize("NFC",valor)
    if any(unicodedata.category(c) in ("Cc","Cf","Cs") and
           not (multilinea and c in "\n\t\r") for c in valor):
        raise ErrorValidacion(f'{campo}: contiene caracteres de control o invisibles no permitidos.')
    valor=valor.strip()
    # Campos estructurados: evita entradas formadas únicamente por números,
    # signos o pictogramas, conservando nombres técnicos como Hormigón H25.
    etiqueta=campo.casefold().replace("_"," ")
    estructurado = etiqueta in {"nombre","nombre de obra","obra","cliente","proyecto","partida","concepto","unidad","categoria","categoría","recurso","nombre de recurso","nombre de partida"}
    if estructurado and valor:
        valor=" ".join(valor.split())
        if not (any(c.isalpha() for c in valor) or (etiqueta=="unidad" and valor in ("%","°"))):
            raise ErrorValidacion(f"{campo}: ingrese un texto descriptivo válido.")
        if any(unicodedata.category(c)=="So" for c in valor) or any(c in "<>" for c in valor):
            raise ErrorValidacion(f"{campo}: contiene símbolos no permitidos.")
    if not valor and not opcional:
        raise ErrorValidacion(f'{campo}: este campo es obligatorio.')
    if len(valor)>limite:
        raise ErrorValidacion(f'{campo}: máximo {limite} caracteres.')
    return valor

def numero(valor,campo,positivo=False,maximo=10**12):
    """Admite decimales normales; limita tamaño y evita valores especiales."""
    try:
        if isinstance(valor,bool) or not isinstance(valor,(str,int,float,Decimal)): raise ValueError()
        cadena=str(valor).strip()
        if len(cadena)>64: raise ValueError()
        # La notación científica en un número JSON puede ser legítima; el
        # texto capturado por un formulario debe ser un decimal explícito.
        if isinstance(valor,str) and not re.fullmatch(r"[0-9]+(?:[.][0-9]+)?|[.][0-9]+",cadena):
            raise ValueError()
        n=Decimal(cadena)
        if not n.is_finite() or n<0 or n>maximo or (positivo and n<Decimal('0.000001')): raise ValueError()
        resultado=float(n)
        if n!=0 and resultado==0: raise ValueError()
        return resultado
    except (InvalidOperation,ValueError,TypeError,OverflowError):
        raise ErrorValidacion(f'{campo}: ingrese un número válido entre {"0,000001" if positivo else "0"} y {maximo}, sin separadores de miles.') from None


def identificador(v,campo):
    """Acepta solo enteros positivos como referencias internas; evita booleanos y tipos incorrectos."""
    if type(v) is not int or not 0<v<2**63: raise ErrorValidacion(f'{campo}: identificador inválido.')
    return v

def contacto(k,v):
    """Valida y normaliza los antecedentes opcionales de contacto del cliente."""
    v=texto(v,k,250,True)
    if not v:return v
    if k=="rut_cliente":
        # Acepta formato sin puntos o agrupación chilena, no separadores arbitrarios.
        if not re.fullmatch(r"(?:[1-9][0-9]{0,7}|[1-9][0-9]{0,1}(?:\.[0-9]{3}){1,2})-?[0-9Kk]",v):
            raise ErrorValidacion("RUT inválido. Ejemplo: 12.345.678-5.")
        s=v.replace(".","").replace("-","").upper()
        cuerpo=s[:-1]
        if not 1<=len(cuerpo)<=8 or int(cuerpo)==0:raise ErrorValidacion("RUT inválido.")
        d=11-sum(int(x)*(2+i%6) for i,x in enumerate(reversed(cuerpo)))%11
        if s[-1]!=("0" if d==11 else "K" if d==10 else str(d)):
            raise ErrorValidacion("RUT: dígito verificador incorrecto.")
        return f"{int(cuerpo):,}".replace(",",".")+"-"+s[-1]
    if k=="correo_cliente":
        if v.count("@")!=1 or len(v)>254:raise ErrorValidacion("Correo electrónico inválido.")
        local,dominio=v.rsplit("@",1)
        if not local or len(local)>64 or local.startswith(".") or local.endswith(".") or ".." in local or not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+",local):
            raise ErrorValidacion("Correo electrónico inválido.")
        try: dominio_ascii=dominio.encode("idna").decode("ascii")
        except UnicodeError:raise ErrorValidacion("Dominio de correo inválido.") from None
        partes=dominio_ascii.split(".")
        if len(partes)<2 or not re.fullmatch(r"[A-Za-z]{2,63}|xn--[A-Za-z0-9-]{2,59}",partes[-1]) or any(not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?",p) for p in partes):
            raise ErrorValidacion("Correo electrónico inválido.")
        return local+"@"+dominio.lower()
    if k=="telefono_cliente":
        if not re.fullmatch(r"\+?[0-9]+(?:[ -]?[0-9]+|[ -]?\([0-9]{1,5}\)[ -]?[0-9]+)*|\(?[0-9]{1,5}\)[ -]?[0-9]+(?:[ -][0-9]+)*",v):
            raise ErrorValidacion("Teléfono inválido. Ejemplo: +56 9 1234 5678.")
        digitos="".join(c for c in v if c.isdigit())
        if not 8<=len(digitos)<=15 or len(set(digitos))==1:
            raise ErrorValidacion("Teléfono inválido.")
    return v


def importe(valor,campo="Monto",positivo=False,maximo=10**12):
    """Montos ingresados: centavos como máximo; nunca un positivo que se muestre cero."""
    n=numero(valor,campo,positivo,maximo)
    d=Decimal(str(n))
    if d!=d.quantize(Decimal("0.01")) or (positivo and d<Decimal("0.01")):
        raise ErrorValidacion(f"{campo}: use hasta dos decimales, mínimo 0,01 si corresponde.")
    return n


def fecha_gasto(valor):
    """Exige fecha calendario real en formato día-mes-año y rechaza fechas futuras."""
    v=texto(valor,"Fecha",10)
    try:f=datetime.strptime(v,"%d-%m-%Y").date()
    except ValueError:raise ErrorValidacion("Fecha inválida: use DD-MM-AAAA.") from None
    if f.year<2000 or f>date.today():
        raise ErrorValidacion("Fecha del gasto: debe ser real, desde el año 2000 hasta hoy.")
    return f.strftime("%d-%m-%Y")


def resultado_monetario(valor,campo="Total"):
    """Controla los resultados, no solo los operandos; limita montos impracticables."""
    return numero(valor,campo,maximo=10**15)


def clave_texto(valor):
    """Normaliza espacios y mayúsculas para comparar nombres sin cambiar el texto almacenado."""
    return " ".join(unicodedata.normalize("NFC",str(valor)).casefold().split())


def proyecto(d):
    """Verifica estructura, cantidades, precios y duplicados del borrador antes de una escritura."""
    if not isinstance(d,dict): raise ErrorValidacion('Proyecto inválido.')
    for k in ('obra','cliente'): d[k]=texto(d.get(k),k)
    d['descripcion']=texto(d.get('descripcion',''),'Descripción',1000,True,True)
    for k in ('gg','utilidad'): d[k]=numero(d.get(k),k,maximo=1000)
    ps=d.get('partidas')
    if not isinstance(ps,list) or not 1<=len(ps)<=100: raise ErrorValidacion('Seleccione entre 1 y 100 partidas.')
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

def argumentos(funcion,args,kwargs):
    """Valida firmas y tipos antes de ejecutar una operación autorizada."""
    if not isinstance(args,list) or not isinstance(kwargs,dict): raise ErrorValidacion('Argumentos inválidos.')
    b=inspect.signature(funcion).bind(*args,**kwargs); b.apply_defaults()
    for k,v in list(b.arguments.items()):
        if v is None and inspect.signature(funcion).parameters[k].default is None: continue
        if k=='solicitud_id':
            if not isinstance(v,str) or not re.fullmatch(r'[a-f0-9]{32}',v):raise ErrorValidacion('Comprobante de guardado inválido.')
        elif k.endswith('_id'): b.arguments[k]=identificador(v,k)
        elif k in ('nombre','cliente','proyecto','partida','concepto','unidad','categoria','codigo','descripcion','direccion_cliente','consideraciones','texto'):
            b.arguments[k]=texto(v,k,{'descripcion':1000,'consideraciones':2000,'direccion_cliente':250,'unidad':50,'categoria':100,'codigo':80}.get(k,150),k in ('descripcion','consideraciones','direccion_cliente','texto','codigo'),k in ('descripcion','consideraciones'))
        elif k in ('rut_cliente','correo_cliente','telefono_cliente'): b.arguments[k]=contacto(k,v)
        elif k=='monto':
            b.arguments[k]=importe(v,k,funcion.__name__ in ('agregar_gasto','actualizar_gasto'))
        elif k in ('cantidad','precio_unitario','gastos_generales','utilidad'):
            b.arguments[k]=numero(v,k,k=='cantidad' or (k=='monto' and funcion.__name__ in ('agregar_gasto','actualizar_gasto')),1000 if k in ('gastos_generales','utilidad') else 10**9 if k=='cantidad' else 10**12)
        elif k=='precio_unitario_esperado':
            b.arguments[k]=numero(v,k,maximo=10**24)
        elif k=='vigencia':
            n=numero(v,k,True,3650)
            if not n.is_integer(): raise ErrorValidacion('Vigencia: ingrese días enteros.')
            b.arguments[k]=int(n)
        elif k=='confirmar_vencida':
            if type(v) is not bool:raise ErrorValidacion('Confirmación de vigencia inválida.')
        elif k=='nuevo_estado':
            if not isinstance(v,str) or v not in ('Emitido','Aprobado','No aplica'):
                raise ErrorValidacion('Estado de cotización inválido.')
        elif k=='fecha':
            b.arguments[k]=fecha_gasto(v)
        elif k=='datos': b.arguments[k]=proyecto(v)
    return b.args,b.kwargs
