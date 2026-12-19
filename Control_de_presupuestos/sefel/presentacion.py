"""Pequeñas utilidades de interfaz compartidas, sin dependencias externas."""
import unicodedata
import re
from .validaciones import numero, importe, ErrorValidacion


def coincide_busqueda(consulta, *campos):
    """Ignora mayúsculas, tildes y espacios sobrantes; % y _ son literales."""
    def normalizar(valor):
        caracteres = unicodedata.normalize("NFKD", str(valor).casefold())
        return " ".join("".join(c for c in caracteres
                                if not unicodedata.combining(c)).split())
    consulta = normalizar(consulta)
    return any(consulta in normalizar(campo) for campo in campos)


def numero_entrada(valor, campo, positivo=False, maximo=10**12):
    """Los importes usan agrupación chilena; cantidades usan decimal explícito."""
    monetario=any(p in campo.casefold() for p in ("monto","precio","costo"))
    if isinstance(valor,str):
        valor=valor.strip()
        if monetario and re.fullmatch(r"[1-9][0-9]{0,2}(?:\.[0-9]{3})+(?:,[0-9]{1,2})?",valor):
            valor=valor.replace(".","").replace(",",".")
        else:
            valor=valor.replace(",",".")
    return importe(valor,campo,positivo,maximo) if campo.casefold()=="monto" else numero(valor,campo,positivo,maximo)


def error_consulta(vista, titulo, error):
    """Conserva lo visible y evita ventanas repetidas durante la sincronización."""
    vista._actualizacion_pendiente = True
    if not getattr(vista, "_actualizando_automaticamente", False):
        from tkinter import messagebox
        messagebox.showerror(titulo, str(error), parent=vista.ventana)
    return False


def restaurar_seleccion(tabla, seleccion):
    """Restaura exclusivamente filas que aún existen, mediante sus IDs."""
    vigentes = [fila for fila in seleccion if tabla.exists(fila)]
    if vigentes:
        tabla.selection_set(*vigentes)
        tabla.focus(vigentes[0])


def moneda_cl(valor):
    """Formato monetario de Chile con dos decimales, igual que los PDF."""
    return "$ " + f"{valor:,.2f}".translate(str.maketrans(",.", ".,"))
