"""Asistente modal: conserva los datos al retroceder y guarda todo al finalizar."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from . import cliente_api as api
from .styles import COLOR_PRINCIPAL
from .validaciones import texto, numero, proyecto, ErrorValidacion

# Ventana modal que conserva los datos del proyecto en memoria hasta confirmar el guardado.
class Asistente:
    # Recibe la ventana principal y una función de actualización; configura la ventana modal y el estado inicial.
    def __init__(self, padre, actualizar):
        self.w=tk.Toplevel(padre); self.w.title('SEFEL | Nueva obra guiada'); self.w.geometry('900x650'); self.w.minsize(740,560); self.w.configure(bg='#F4F5F7'); self.w.transient(padre); self.w.grab_set()
        self.actualizar=actualizar; self.paso=0; self.partidas=[]
        # Las variables Tkinter conservan los antecedentes aunque se destruyan y reconstruyan los controles.
        self.datos={k:tk.StringVar(self.w,value=v) for k,v in [('obra',''),('descripcion',''),('cliente',''),('gg','12'),('utilidad','15')]}
        self.mostrar()
    # Estilos locales: no alteran las demás pantallas del sistema.
    # Define estilos ttk locales para mantener la apariencia clara del asistente.
    def estilos(self):
        st=ttk.Style(self.w)
        st.configure('Guia.TFrame',background='#FFFFFF')
        st.configure('Guia.TLabel',background='#FFFFFF',foreground='#26313D',font=('Segoe UI',10))
        st.configure('Guia.TEntry',padding=9,font=('Segoe UI',11))
        st.configure('Guia.TButton',padding=(12,8),font=('Segoe UI',10))
    # Crea etiqueta y entrada enlazada a una StringVar, conservando el valor al reconstruir la pantalla.
    def campo(self, padre, etiqueta, variable):
        ttk.Label(padre,text=etiqueta,style='Guia.TLabel').pack(anchor='w',pady=(16,6))
        ttk.Entry(padre,textvariable=variable,style='Guia.TEntry',font=('Segoe UI',11)).pack(fill='x')
    # Reconstruye los controles según la sección activa y presenta la revisión estimada antes del guardado.
    def mostrar(self):
        for w in self.w.winfo_children(): w.destroy()
        self.estilos()
        titulos=['Obra','Partidas','APU','Cantidades','Cotización','Revisión']
        encabezado=tk.Frame(self.w,bg=COLOR_PRINCIPAL)
        encabezado.pack(fill='x')
        tk.Label(encabezado,text='SEFEL  |  Nueva obra y cotización',bg=COLOR_PRINCIPAL,fg='white',font=('Segoe UI',15,'bold'),padx=24,pady=17).pack(anchor='w')
        # Navegación visual sin números: destaca la sección actual.
        nav=tk.Frame(self.w,bg='#FFFFFF'); nav.pack(fill='x',padx=22,pady=(18,0))
        for i,t in enumerate(titulos):
            nav.columnconfigure(i,weight=1,uniform='etapas')
            celda=tk.Frame(nav,bg='#FFFFFF'); celda.grid(row=0,column=i,sticky='ew')
            color=COLOR_PRINCIPAL if i==self.paso else '#52606D' if i<self.paso else '#697586'
            tk.Label(celda,text=t,bg='#FFFFFF',fg=color,font=('Segoe UI',10,'bold' if i==self.paso else 'normal'),pady=12).pack(fill='x')
            tk.Frame(celda,bg=COLOR_PRINCIPAL if i<=self.paso else '#E3E7EC',height=3).pack(fill='x',padx=4)
        # Pie fijo: las acciones permanecen visibles al reducir la ventana.
        b=tk.Frame(self.w,bg='#FFFFFF',padx=24,pady=14); b.pack(side='bottom',fill='x')
        tk.Button(b,text='Cancelar',command=self.w.destroy,bg='#FFFFFF',fg='#52606D',relief='flat',font=('Segoe UI',10),padx=14,pady=8).pack(side='left')
        if self.paso: ttk.Button(b,text='Anterior',style='Guia.TButton',command=lambda:self.mover(-1)).pack(side='left',padx=8)
        tk.Button(b,text='Guardar proyecto' if self.paso==5 else 'Continuar  →',command=self.guardar if self.paso==5 else lambda:self.mover(1),bg=COLOR_PRINCIPAL,fg='white',activebackground='#A51F1F',activeforeground='white',relief='flat',font=('Segoe UI',11,'bold'),padx=20,pady=9).pack(side='right')
        f=ttk.Frame(self.w,padding=24,style='Guia.TFrame'); f.pack(fill='both',expand=True,padx=22,pady=(12,18))
        tk.Label(f,text=['Antecedentes de la obra','Partidas','Análisis de precios unitarios','Cantidades de trabajo','Cotización','Revisión final'][self.paso],bg='white',fg='#171717',font=('Segoe UI',20,'bold')).pack(anchor='w',pady=(0,8))
        tk.Label(f,text=['Identifica el proyecto que deseas presupuestar.','Define los trabajos que forman parte de la obra.','Asocia los recursos y sus consumos.','Define cuánto trabajo se realizará.','Completa los antecedentes comerciales.','Comprueba los datos antes de guardar.'][self.paso],bg='white',fg='#52606D',font=('Segoe UI',10),wraplength=650,justify='left').pack(anchor='w',pady=(0,10))
        if self.paso==0:
            self.campo(f,'Nombre de la obra',self.datos['obra']); self.campo(f,'Descripción',self.datos['descripcion'])
        elif self.paso in (1,2,3):
            ttk.Label(f,style="Guia.TLabel",text=['','Agregue partidas nuevas o reutilice las existentes.','Configure los recursos de cada partida nueva.','Indique la cantidad de trabajo de cada partida.'][self.paso]).pack(anchor='w')
            self.lista=tk.Listbox(f,height=8,font=('Segoe UI',11),bg='#F8FAFC',fg='#26313D',selectbackground='#F8E5E5',selectforeground='#A51F1F',relief='flat',highlightthickness=1,highlightbackground='#D9DEE5',activestyle='none'); self.lista.pack(fill='both',expand=True,pady=10)
            for p in self.partidas: self.lista.insert('end',f"{p['nombre']} | {p['unidad']} | cantidad: {p['cantidad']} | {'APU existente' if p.get('id') else str(len(p['recursos']))+' recursos'}")
            if self.paso==1:
                ttk.Button(f,style='Guia.TButton',text='Nueva partida',command=self.nueva).pack(side='left'); ttk.Button(f,style='Guia.TButton',text='Usar partida existente',command=self.existente).pack(side='left'); ttk.Button(f,style='Guia.TButton',text='Quitar',command=self.quitar).pack(side='left')
            elif self.paso==2: ttk.Button(f,style='Guia.TButton',text='Configurar recursos de partida seleccionada',command=self.recursos).pack(anchor='w')
            else: ttk.Button(f,style='Guia.TButton',text='Cambiar cantidad',command=self.cantidad).pack(anchor='w')
        elif self.paso==4:
            for k,t in [('cliente','Cliente'),('gg','Gastos generales (%)'),('utilidad','Utilidad (%)')]: self.campo(f,t,self.datos[k])
        else:
            # Estimar el costo directo usando los precios disponibles en el cliente; el servidor recalcula al guardar.
            directo=sum(p['cantidad']*(p.get('precio',0) if p.get('id') else sum(r['cantidad']*r['precio'] for r in p['recursos'])) for p in self.partidas)
            # Sumar gastos generales y utilidad sobre costo directo y aplicar IVA del 19 %.
            total=directo*(1+(float(self.datos['gg'].get())+float(self.datos['utilidad'].get()))/100)*1.19
            ttk.Label(f,style="Guia.TLabel",text=f"Obra: {self.datos['obra'].get()}\nCliente: {self.datos['cliente'].get()}\nPartidas: {len(self.partidas)}\nCosto directo estimado: ${directo:,.0f}\nTotal estimado con IVA: ${total:,.0f}\n\nSe guardará una cotización en elaboración.\nAl aprobarla, seleccione esta obra para traspasar el presupuesto.",justify='left').pack(anchor='w')
    # Valida la sección actual antes de avanzar; al retroceder conserva los datos en memoria.
    def mover(self,d):
        # Validar únicamente al avanzar para permitir volver a corregir información.
        if d>0:
            if self.paso==0:
                try:
                    texto(self.datos['obra'].get(),'Nombre de obra'); texto(self.datos['descripcion'].get(),'Descripción',1000,True)
                except ErrorValidacion as e: return self.error(str(e))
            if self.paso==1 and not self.partidas: return self.error('Agregue una partida')
            if self.paso==2 and any(not p.get('id') and not p['recursos'] for p in self.partidas): return self.error('Complete todos los APU')
            if self.paso==4:
                import math
                try:
                    texto(self.datos['cliente'].get(),'Cliente')
                    for k in ('gg','utilidad'): numero(self.datos[k].get(),k,maximo=1000)
                except ValueError: return self.error('Complete cliente y porcentajes válidos')
        # Cambiar la sección interna y reconstruir la interfaz sin mostrar números de paso.
        self.paso+=d; self.mostrar()
    # Muestra un mensaje de error asociado a la ventana modal.
    def error(self,t): messagebox.showerror('SEFEL',t,parent=self.w)
    # Solicita texto mediante un diálogo; cancelar devuelve None.
    def preguntar(self,t): return simpledialog.askstring('SEFEL',t,parent=self.w)
    # Devuelve el índice seleccionado o None cuando no hay selección.
    def seleccion(self):
        s=self.lista.curselection(); return s[0] if s else None
    # Solicita nombre y unidad y añade una partida provisional con cantidad inicial uno.
    def nueva(self):
        n=self.preguntar('Nombre de partida'); u=self.preguntar('Unidad de medida (puede escribir cualquiera)') if n else None
        if n and u: self.partidas.append(dict(nombre=n,unidad=u,cantidad=1,recursos=[])); self.mostrar()
    # Presenta filas disponibles y devuelve la fila elegida, restaurando el control modal al cerrar.
    def elegir(self,filas,formato):
        if not filas: self.error('No hay registros disponibles'); return None
        w=tk.Toplevel(self.w); w.title('Seleccionar'); w.geometry('600x350'); w.transient(self.w); w.grab_set(); l=tk.Listbox(w); l.pack(fill='both',expand=True)
        for r in filas:l.insert('end',formato(r))
        resultado=[]
        # Recupera la fila seleccionada y cierra el diálogo de selección.
        def aceptar():
            if l.curselection(): resultado.append(filas[l.curselection()[0]]); w.destroy()
        ttk.Button(w,text='Seleccionar',command=aceptar).pack(); self.w.wait_window(w); self.w.grab_set(); return resultado[0] if resultado else None
    # Consulta partidas presupuestables y excluye las ya seleccionadas antes de reutilizarlas.
    def existente(self):
        r=self.elegir([r for r in api.obtener_partidas_presupuestables() if r[0] not in [p.get('id') for p in self.partidas]],lambda r:f'{r[1]} | {r[2]}')
        if r:self.partidas.append(dict(id=r[0],nombre=r[2],unidad=r[3],precio=r[4],cantidad=1)); self.mostrar()
    # Elimina la selección de la lista provisional; no elimina registros del servidor.
    def quitar(self):
        i=self.seleccion()
        if i is not None:self.partidas.pop(i); self.mostrar()
    # Solicita una cantidad positiva y actualiza la partida provisional.
    def cantidad(self):
        i=self.seleccion()
        if i is not None:
            n=simpledialog.askfloat('Cantidad','Cantidad de trabajo',minvalue=0.000001,parent=self.w)
            if n:self.partidas[i]['cantidad']=n; self.mostrar()
    # Abre el editor de recursos de una partida nueva; los APU existentes se editan en su módulo.
    def recursos(self):
        i=self.seleccion()
        if i is None:return self.error('Seleccione una partida')
        p=self.partidas[i]
        if p.get('id'):return self.error('Esta partida ya tiene APU. Puede editarlo en el módulo APU.')
        w=tk.Toplevel(self.w); w.title('Recursos del APU'); w.geometry('600x400'); w.transient(self.w); w.grab_set(); l=tk.Listbox(w); l.pack(fill='both',expand=True)
        # Reconstruye la lista de recursos a partir del estado provisional.
        def refrescar():
            l.delete(0,'end')
            for r in p['recursos']:l.insert('end',f"{r['nombre']} | {r['cantidad']} × ${r['precio']:,.2f}")
        # Crea un recurso provisional o reutiliza uno activo, solicita consumo y actualiza la lista.
        def agregar(nuevo):
            if nuevo:
                n=self.preguntar('Nombre del recurso'); c=self.preguntar('Categoría (Material, Equipo, Mano de obra u otra)') if n else None; u=self.preguntar('Unidad de medida') if c else None
                precio=simpledialog.askfloat('Precio','Precio unitario',minvalue=0,parent=self.w) if u else None
                if precio is None:return
                r=dict(nombre=n,categoria=c,unidad=u,precio=precio)
            else:
                x=self.elegir([r for r in api.obtener_recursos_activos() if r[0] not in [a.get('id') for a in p['recursos']]],lambda r:f'{r[1]} | {r[2]} | ${r[5]:,.0f}')
                if not x:return
                r=dict(id=x[0],nombre=x[2],precio=x[5])
            q=simpledialog.askfloat('Consumo','Cantidad por unidad de partida',minvalue=0.000001,parent=self.w)
            if q:r['cantidad']=q;p['recursos'].append(r);refrescar()
            w.grab_set()
        # Elimina la selección de la lista provisional; no elimina registros del servidor.
        def quitar():
            if l.curselection():p['recursos'].pop(l.curselection()[0]);refrescar()
        ttk.Button(w,text='Reutilizar recurso',command=lambda:agregar(False)).pack(side='left');ttk.Button(w,text='Nuevo recurso',command=lambda:agregar(True)).pack(side='left');ttk.Button(w,text='Quitar',command=quitar).pack(side='left');ttk.Button(w,text='Listo',command=w.destroy).pack(side='right');refrescar();self.w.wait_window(w);self.w.grab_set();self.mostrar()
    # Valida el proyecto completo, solicita el guardado por API y actualiza la vista solo si la operación resulta exitosa.
    def guardar(self):
        try:r=api.crear_proyecto_guiado(proyecto(dict({k:v.get() for k,v in self.datos.items()},partidas=self.partidas)))
        except (api.ErrorAPI,ErrorValidacion) as e:return self.error(str(e))
        messagebox.showinfo('Proyecto guardado',f"Obra OBR-{r['obra']:06d}\nCotización COT-{r['cotizacion']:06d}\nAbra Cotizaciones para emitir y aprobar.",parent=self.w);self.w.destroy();self.actualizar()
