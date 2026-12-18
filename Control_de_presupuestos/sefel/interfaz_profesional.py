"""Servicios de presentación compartidos; no modifican las reglas de negocio."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime
from decimal import Decimal, InvalidOperation
import queue
import threading
from . import cliente_api as api
from .configuracion import VERSION, HOST, TLS

# Los filtros duran únicamente durante la sesión del usuario.
FILTROS = {}
NAVEGACION = {"Obras","Recursos","Partidas","APU","Presupuestos","Gastos",
              "Comparar costos","Reportes","Cotizaciones","Cerrar sesión",
              "Volver","Volver a presupuestos","Volver a obras"}
ACCIONES = ("guardar","registrar","confirmar","aprobar","emitir","generar",
            "desactivar","activar","eliminar","quitar","agregar","exportar")

def confirmar_salida(ventana):
    """Evita descartar una captura parcial al cambiar de módulo o cerrar."""
    vista = getattr(ventana, "_vista_sefel", None)
    if vista and vista not in (None,):
        for nombre in ("entrada_partida","entrada_concepto","entrada_monto","entrada_cantidad"):
            campo = getattr(vista, nombre, None)
            if campo is not None and campo.get().strip():
                return messagebox.askyesno("Cambios pendientes", "Hay datos sin guardar. ¿Desea salir y descartarlos?", parent=ventana)
    return True

def captura_actual(ventana):
    """Devuelve la ruta Tcl de la captura, incluso en listas desplegables nativas.

    grab_current() intenta convertir la ruta de Tk en un objeto Python.
    El popdown de ttk.Combobox solo existe en Tcl y no tiene dicho objeto.
    """
    if isinstance(ventana, tk.Misc):
        return str(ventana.tk.call("grab", "current", ventana._w) or "")
    return str(ventana.grab_current() or "")


def hijos_python(raiz):
    """Excluye ventanas internas de Tcl que Tkinter no puede representar."""
    if not isinstance(raiz, tk.Misc):
        return raiz.winfo_children()
    hijos = []
    for ruta in raiz.tk.splitlist(raiz.tk.call("winfo", "children", raiz._w)):
        try:
            hijos.append(raiz.nametowidget(ruta))
        except KeyError:
            # Menús y listas emergentes nativas no son formularios de SEFEL.
            continue
    return hijos


def hay_modal(ventana):
    """No recargar una vista mientras el usuario interactúa con un diálogo."""
    return bool(captura_actual(ventana)) or any(
        isinstance(w, tk.Toplevel) for w in hijos_python(ventana)
    )


def widgets(raiz):
    for hijo in hijos_python(raiz):
        yield hijo
        yield from widgets(hijo)

def valores_entrada(dialogo):
    """Compara los valores, no eventos de teclado; escribir y deshacer no ensucia."""
    valores=[]
    for w in widgets(dialogo):
        if isinstance(w,(tk.Entry,ttk.Entry,ttk.Combobox,tk.Spinbox,ttk.Spinbox)):
            valores.append(w.get())
        elif isinstance(w,tk.Text):
            valores.append(w.get("1.0","end-1c"))
    return tuple(valores)

def proteger_modal(dialogo):
    if getattr(dialogo,"_vigilar_sefel",False):
        return
    dialogo._vigilar_sefel=True
    inicial=valores_entrada(dialogo)
    if not inicial:
        return
    original=dialogo.protocol("WM_DELETE_WINDOW")
    def confirmar():
        return (valores_entrada(dialogo)==inicial or
                messagebox.askyesno("Cambios pendientes","¿Descartar los cambios sin guardar?",parent=dialogo))
    def cerrar():
        if confirmar():
            if original: dialogo.tk.call(original)
            else: dialogo.destroy()
    dialogo.protocol("WM_DELETE_WINDOW",cerrar)
    for w in widgets(dialogo):
        if isinstance(w,(tk.Button,ttk.Button)) and str(w.cget("text")).lower()=="cancelar":
            comando=w.cget("command")
            if comando:
                w.configure(command=lambda c=comando: dialogo.tk.call(c) if confirmar() else None)

def clave_orden(valor):
    """Orden numérico para montos chilenos y texto natural para códigos."""
    texto=str(valor).strip()
    try:
        if texto.startswith("$"):
            numero=Decimal(texto[1:].replace(".","").replace(",",".").strip())
        else: numero=Decimal(texto)
        if numero.is_finite(): return (0,numero)
    except InvalidOperation:
        pass
    return (1,texto.casefold())

def ordenar_tabla(tabla,columna,desc=False):
    filas=sorted(tabla.get_children(),key=lambda iid:clave_orden(tabla.set(iid,columna)),reverse=desc)
    for posicion,iid in enumerate(filas):
        tabla.move(iid,"",posicion)
    tabla.heading(columna,command=lambda:ordenar_tabla(tabla,columna,not desc))

def preparar_widget(evento):
    w=evento.widget
    if isinstance(w,ttk.Treeview) and not getattr(w,"_orden_sefel",False):
        w._orden_sefel=True
        for c in w["columns"]:
            w.heading(c,command=lambda c=c:ordenar_tabla(w,c))
    if isinstance(w,tk.Toplevel):
        # Espera a que el formulario termine de construir sus controles.
        w.after_idle(lambda: proteger_modal(w) if w.winfo_exists() and captura_actual(w)==str(w) else None)
    if not isinstance(w,(tk.Button,ttk.Button)) or getattr(w,"_seguro_sefel",False):
        return
    texto=str(w.cget("text")).strip()
    comando=w.cget("command")
    if not comando or not (texto in NAVEGACION or texto.lower().startswith(ACCIONES)):
        return
    w._seguro_sefel=True
    def ejecutar():
        if texto in NAVEGACION and not confirmar_salida(w.winfo_toplevel()):
            return
        if getattr(w,"_ocupado_sefel",False):
            return
        w._ocupado_sefel=True
        anterior=w.cget("state")
        w.configure(state="disabled")
        w.update_idletasks()
        try:
            w.tk.call(comando)
        finally:
            if w.winfo_exists():
                def liberar():
                    if w.winfo_exists():
                        w._ocupado_sefel=False
                        if str(w.cget("state"))=="disabled":
                            w.configure(state=anterior)
                w.after(350,liberar)
    w.configure(command=ejecutar)

def modal(ventana,titulo,medidas="680x430"):
    d=tk.Toplevel(ventana)
    d.title(titulo); d.geometry(medidas); d.transient(ventana); d.grab_set()
    return d

def tabla_modal(d, columnas, titulos):
    t=ttk.Treeview(d,columns=columnas,show="headings",height=9)
    for c,etiqueta in zip(columnas,titulos):
        t.heading(c,text=etiqueta); t.column(c,width=120)
    t.pack(fill="both",expand=True,padx=12,pady=10)
    return t

def manejar(d,fn):
    try: return fn()
    except (api.ErrorAPI,ValueError) as e: messagebox.showerror("SEFEL",str(e),parent=d)

def usuarios(ventana):
    d=modal(ventana,"Administración de cuentas","760x410")
    t=tabla_modal(d,("usuario","rol","estado"),("Usuario","Perfil","Estado"))
    def cargar():
        filas=api.auth("listar_usuarios")
        t.delete(*t.get_children())
        for u,r,a,c in filas: t.insert("","end",iid=u,values=(u,r,"Activa" if a else "Deshabilitada"))
    def seleccionar():
        if not t.selection(): raise ValueError("Seleccione una cuenta.")
        return t.selection()[0]
    def nueva():
        u=simpledialog.askstring("Cuenta nueva","Nombre de usuario (letras, números, guion o punto):",parent=d)
        if not u: return
        r=messagebox.askyesnocancel("Perfil","¿Es una cuenta de Administración? Sí: Administración. No: Gerencia.",parent=d)
        if r is None: return
        c=simpledialog.askstring("Contraseña de la cuenta","Mínimo 15 caracteres. Se conservará hasta un cambio voluntario.",show="*",parent=d)
        if c is None: return
        api.auth("crear_cuenta",usuario=u,clave=c,rol="administrador" if r else "gerencia"); cargar()
    def cambiar():
        u=seleccionar(); activo=t.item(u,"values")[2]!="Activa"
        if messagebox.askyesno("Confirmar",f"¿{'Habilitar' if activo else 'Deshabilitar'} la cuenta {u}?",parent=d):
            api.auth("cambiar_estado_cuenta",usuario=u,activo=activo); cargar()
    def temporal():
        u=seleccionar()
        c=simpledialog.askstring("Restablecer contraseña",f"Nueva contraseña para {u} (mínimo 15 caracteres).",show="*",parent=d)
        if c and messagebox.askyesno("Confirmar","Se cerrará la sesión de esa cuenta. ¿Continuar?",parent=d):
            api.auth("asignar_clave_temporal",usuario=u,clave=c); cargar()
    barra=ttk.Frame(d); barra.pack(pady=12)
    for texto,fn in (("Nueva cuenta",nueva),("Habilitar / deshabilitar",cambiar),("Restablecer contraseña",temporal),("Actualizar",cargar)):
        ttk.Button(barra,text=texto,command=lambda f=fn:manejar(d,f)).pack(side="left",padx=4)
    manejar(d,cargar)

def mi_clave(ventana):
    actual=simpledialog.askstring("Mi cuenta","Contraseña actual:",show="*",parent=ventana)
    if actual is None: return
    nueva=simpledialog.askstring("Mi cuenta","Nueva contraseña (mínimo 15 caracteres):",show="*",parent=ventana)
    if nueva is None: return
    if nueva!=simpledialog.askstring("Mi cuenta","Repita la contraseña nueva:",show="*",parent=ventana):
        messagebox.showwarning("Contraseña","Las contraseñas no coinciden.",parent=ventana); return
    if manejar(ventana,lambda:api.auth("cambiar_mi_clave",anterior=actual,nueva=nueva)):
        try: api.logout()
        except api.ErrorAPI: pass
        for w in ventana.winfo_children(): w.destroy()
        from .login import LoginView
        LoginView(ventana)
        messagebox.showinfo("Contraseña","Contraseña actualizada. Inicie sesión nuevamente.",parent=ventana)

def eventos(ventana):
    d=modal(ventana,"Registro de seguridad","860x460")
    t=tabla_modal(d,("fecha","usuario","evento","origen"),("Fecha","Usuario","Evento","Origen"))
    t.column("evento",width=340); t.column("fecha",width=170)
    def cargar():
        filas=api.auth("listar_eventos"); t.delete(*t.get_children())
        for fecha,u,e,o in filas:
            t.insert("","end",values=(datetime.fromtimestamp(fecha).strftime("%d/%m/%Y %H:%M:%S"),u,e,o))
    ttk.Button(d,text="Actualizar",command=lambda:manejar(d,cargar)).pack(pady=6)
    manejar(d,cargar)

def respaldos(ventana):
    d=modal(ventana,"Respaldos y recuperación","620x340")
    habilitado=tk.BooleanVar(master=d)
    intervalo=tk.StringVar(master=d,value="24")
    estado=tk.StringVar(master=d,value="Consultando...")
    ttk.Label(d,text="Respaldo automático del servidor",font=("Arial",13,"bold")).pack(pady=15)
    ttk.Checkbutton(d,text="Activar respaldo automático cifrado",variable=habilitado).pack()
    ttk.Label(d,text="Intervalo en horas (1 a 168)").pack(pady=(10,3))
    ttk.Spinbox(d,from_=1,to=168,textvariable=intervalo,width=8).pack()
    ttk.Label(d,textvariable=estado,wraplength=550,justify="center").pack(pady=15)
    def mostrar(info):
        if info:
            habilitado.set(info["habilitado"]); intervalo.set(str(info["intervalo"]))
            fecha=datetime.fromtimestamp(info["ultimo"]).strftime("%d/%m/%Y %H:%M") if info["ultimo"] else "Aún no realizado"
            estado.set(f"Último respaldo verificado: {fecha}\\n{info.get('nombre') or ''}\\n{info.get('error') or ''}")
    def guardar():
        if manejar(d,lambda:api.auth("configurar_respaldos",habilitado=habilitado.get(),intervalo=int(intervalo.get()))):
            estado.set("Configuración guardada."); mostrar(manejar(d,lambda:api.auth("estado_respaldos")))
    def crear():
        boton.configure(state="disabled"); estado.set("Creando y verificando el respaldo. Espere...")
        cola=queue.Queue(); token=api.TOKEN
        def trabajo():
            try: cola.put((True,api.solicitud(8000,"crear_respaldo",{},token=token)["resultado"]))
            except Exception: cola.put((False,"No se confirmó el respaldo. Consulte su estado antes de volver a intentar."))
        def revisar():
            if not d.winfo_exists() or token!=api.TOKEN: return
            try: ok,valor=cola.get_nowait()
            except queue.Empty: d.after(150,revisar); return
            boton.configure(state="normal")
            if ok: mostrar(valor)
            else: estado.set(valor)
        threading.Thread(target=trabajo,daemon=True).start(); d.after(150,revisar)
    barra=ttk.Frame(d); barra.pack()
    ttk.Button(barra,text="Guardar configuración",command=guardar).pack(side="left",padx=4)
    boton=ttk.Button(barra,text="Crear respaldo ahora",command=crear); boton.pack(side="left",padx=4)
    ttk.Label(d,text="Para restaurar: cierre las sesiones, detenga el servidor y use Respaldos_SEFEL.bat.",wraplength=520).pack(pady=12)
    mostrar(manejar(d,lambda:api.auth("estado_respaldos")))

def ayuda(ventana):
    d=modal(ventana,"Ayuda de SEFEL","640x400")
    texto=tk.Text(d,wrap="word",padx=18,pady=14)
    texto.insert("1.0","SEFEL · "+VERSION+"\\n\\n"
       "Obras: cree una obra y siga el asistente para registrar partida, recursos, APU y presupuesto.\\n\\n"
       "Cotizaciones: prepare, emita y apruebe la oferta para traspasar los costos a la obra.\\n\\n"
       "Gastos y Comparar costos: registre costos reales y consulte desviaciones.\\n\\n"
       "Reportes: exporte PDF o Excel. Pulse un encabezado de tabla para ordenar.\\n\\n"
       "Administración: gestione cuentas, seguridad y respaldos desde el menú superior.\\n\\n"
       f"Conexión: {HOST} · {'HTTPS' if TLS else 'HTTP local'}\\n"
       "Si pierde conexión, compruebe el servidor. No repita una escritura sin verificar si se guardó.")
    texto.configure(state="disabled"); texto.pack(fill="both",expand=True)

def configurar_vista(vista):
    v=vista.ventana
    if not isinstance(v,tk.Tk): return
    v._vista_sefel=vista
    anterior=getattr(v,"_menu_sefel",None)
    menu=tk.Menu(v); v.config(menu=menu); v._menu_sefel=menu
    if anterior and anterior.winfo_exists(): anterior.destroy()
    def inicio():
        if confirmar_salida(v):
            from .main_view import MainView
            MainView(v,vista.usuario,vista.rol)
    menu.add_command(label="Inicio / Obras",command=inicio)
    cuenta=tk.Menu(menu,tearoff=False); cuenta.add_command(label="Cambiar contraseña (opcional)",command=lambda:mi_clave(v))
    menu.add_cascade(label="Mi cuenta",menu=cuenta)
    if vista.rol=="administrador":
        admin=tk.Menu(menu,tearoff=False)
        admin.add_command(label="Cuentas y permisos",command=lambda:usuarios(v))
        admin.add_command(label="Registro de seguridad",command=lambda:eventos(v))
        admin.add_command(label="Respaldos",command=lambda:respaldos(v))
        menu.add_cascade(label="Administración",menu=admin)
    menu.add_command(label="Ayuda",command=lambda:ayuda(v))
    menu.add_command(label="v"+VERSION, state="disabled")
    menu.add_command(label="Verificando conexión...",state="disabled")
    v._estado_menu=menu

def indicar(v,estado):
    if isinstance(v,tk.Tk) and getattr(v,"_estado_menu",None):
        v._estado_menu.entryconfigure("end",label=estado)

def validar_en_campo(campo, comprobador):
    """Retroalimentación inmediata; guardar siempre vuelve a validar."""
    if not isinstance(campo,(tk.Entry,ttk.Entry,ttk.Combobox,tk.Text)):
        return
    original=campo.cget("style") if isinstance(campo,(ttk.Entry,ttk.Combobox)) else None
    if original is not None:
        estilo=ttk.Style(campo)
        clase="TCombobox" if isinstance(campo,ttk.Combobox) else "TEntry"
        invalido="Invalido."+clase
        estilo.configure(invalido,fieldbackground="#FFF1F1",foreground="#9B1C1C")
        estilo.map(invalido,fieldbackground=[("!disabled","#FFF1F1")])
    def revisar(evento=None):
        try:
            valor=campo.get("1.0","end-1c") if isinstance(campo,tk.Text) else campo.get()
            comprobador(valor)
            valido=True
        except (ValueError,TypeError):
            valido=False
        if original is not None:
            campo.configure(style=original if valido else invalido)
        else:
            campo.configure(highlightthickness=1,highlightbackground="#D9D9D9" if valido else "#C62828",
                             highlightcolor="#3A8050" if valido else "#C62828")
    campo.bind("<FocusOut>",revisar,add="+")
    campo.bind("<KeyRelease>",revisar,add="+")

def validar_formulario(campos, reglas):
    """Valida todos los campos de una vez y enfoca el primero inválido."""
    datos={}
    for nombre,comprobador in reglas.items():
        campo=campos[nombre]
        try:
            valor=campo.get("1.0","end-1c") if isinstance(campo,tk.Text) else campo.get()
            datos[nombre]=comprobador(valor)
        except ValueError:
            campo.focus_set()
            raise
    return datos
