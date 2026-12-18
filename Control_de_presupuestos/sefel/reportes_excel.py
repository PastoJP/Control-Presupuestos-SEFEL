"""Exportación Excel: datos numéricos editables y textos sin fórmulas activas."""
import os
import tempfile
from pathlib import Path
from datetime import datetime
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from . import cliente_api as api

def crear_libro(ruta,titulo,columnas,filas,notas=()):
    """Publica solo después de comprobar el archivo; no trunca un reporte previo."""
    ruta=Path(ruta)
    wb=Workbook(); hoja=wb.active; hoja.title="SEFEL"
    hoja.append([titulo]); hoja["A1"].font=Font(size=16,bold=True,color="C62828")
    hoja.append(["Generado",datetime.now().strftime("%d/%m/%Y %H:%M")])
    hoja.append(list(columnas)); maxcol=len(columnas)
    for celda in hoja[3]:
        celda.fill=PatternFill("solid",fgColor="C62828")
        celda.font=Font(color="FFFFFF",bold=True)
    for fila in filas:
        hoja.append(list(fila))
        for celda in hoja[hoja.max_row]:
            # Una descripción ingresada por un usuario jamás será una fórmula.
            if isinstance(celda.value,str): celda.data_type="s"
            elif isinstance(celda.value,(float,int)): celda.number_format="#,##0.00"
    fin=hoja.max_row
    hoja.auto_filter.ref=f"A3:{get_column_letter(maxcol)}{fin}"
    hoja.freeze_panes="A4"
    for nota in notas:
        hoja.append(list(nota))
        for celda in hoja[hoja.max_row]:
            if isinstance(celda.value,str): celda.data_type="s"
    for columna in range(1,maxcol+1):
        largo=max((len(str(hoja.cell(f,columna).value or "")) for f in range(3,hoja.max_row+1)),default=12)
        hoja.column_dimensions[get_column_letter(columna)].width=min(65,max(13,largo+3))
    fd,temporal=tempfile.mkstemp(prefix=".sefel-",suffix=".xlsx",dir=ruta.parent); os.close(fd)
    try:
        wb.save(temporal)
        verificacion=load_workbook(temporal,read_only=True); verificacion.close()
        os.replace(temporal,ruta)
    finally:
        wb.close()
        Path(temporal).unlink(missing_ok=True)

def reporte_recursos(ruta):
    crear_libro(ruta,"Listado de recursos",["Código","Descripción","Categoría","Unidad","Precio unitario","Estado"],
                [(r[1],r[2],r[3],r[4],r[5],"Activo" if r[6] else "Inactivo") for r in api.obtener_recursos()])

def reporte_apu(ruta,partida_id,nombre):
    datos=api.obtener_detalle_apu(partida_id)
    crear_libro(ruta,"Detalle APU - "+nombre,["Código","Recurso","Categoría","Unidad","Consumo","P. unitario","Costo parcial"],
                [r[2:9] for r in datos], [("Costo directo unitario",sum(r[8] for r in datos))])

def reporte_partidas(ruta):
    filas=[]
    for p in api.obtener_partidas():
        detalle=api.obtener_detalle_apu(p[0])
        filas.append((p[1],p[2],p[4],"Sí" if detalle else "No",sum(r[8] for r in detalle),"Activa" if p[5] else "Inactiva"))
    crear_libro(ruta,"Listado de partidas",["Código","Nombre","Unidad","APU asociado","Costo directo unitario","Estado"],filas)

def reporte_presupuesto_detallado(ruta,cotizacion_id):
    datos=api.obtener_cotizacion_completa(cotizacion_id)
    cot,d,t=datos["cotizacion"],datos["detalles"],datos["totales"]
    if not d: raise ValueError("La cotización no contiene partidas.")
    crear_libro(ruta,f"Presupuesto COT-{cotizacion_id:06d}",["Código","Partida","Unidad","Cantidad","Precio unitario","Subtotal"],
                [(r[2],r[3],r[4],r[5],r[6],r[7]) for r in d],
                [("Cliente",cot[1]),("Proyecto",cot[2]),("Fecha",cot[3]),("Estado",cot[8])]+[(k.replace("_"," ").capitalize(),v) for k,v in t.items()])

def reporte_resumen_presupuestos(ruta):
    filas=[]
    for c in api.obtener_cotizaciones():
        filas.append((f"COT-{c[0]:06d}",c[3],c[2],c[1],c[8],api.obtener_totales_cotizacion(c[0])["total"]))
    crear_libro(ruta,"Resumen de presupuestos",["Código","Fecha","Proyecto","Cliente","Estado","Total"],filas)
