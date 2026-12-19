"""Asistente modal: conserva los datos al retroceder y guarda todo al finalizar."""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from . import cliente_api as api
from .styles import COLOR_PRINCIPAL
from .validaciones import texto, numero, proyecto, ErrorValidacion
from .presentacion import numero_entrada, coincide_busqueda, moneda_cl

class Asistente:
    def __init__(self, padre, actualizar):
        """Inicializa el borrador de la obra y mantiene una referencia para actualizar la pantalla al guardar."""
        self.w=tk.Toplevel(padre); self.w.title('SEFEL | Nueva obra guiada'); self.w.geometry('900x650'); self.w.minsize(740,560); self.w.configure(bg='#F4F5F7'); self.w.transient(padre); self.w.grab_set()
        self.actualizar=actualizar; self.paso=0; self.partidas=[]
        self.guardando = False
        self.w._vigilar_sefel=True  # El asistente ya controla su cancelación.
        self.w.protocol("WM_DELETE_WINDOW", self.cancelar)
        self.datos={k:tk.StringVar(self.w,value=v) for k,v in [('obra',''),('descripcion',''),('cliente',''),('gg','12'),('utilidad','15')]}
        self.mostrar()
    # Estilos locales: no alteran las demás pantallas del sistema.
    def estilos(self):
        """Centraliza los colores y la apariencia del asistente."""
        st=ttk.Style(self.w)
        st.configure('Guia.TFrame',background='#FFFFFF')
        st.configure('Guia.TLabel',background='#FFFFFF',foreground='#26313D',font=('Segoe UI',10))
        st.configure('Guia.TEntry',padding=9,font=('Segoe UI',11))
        st.configure('Guia.TButton',padding=(12,8),font=('Segoe UI',10))
    def cancelar(self):
        """Permite abandonar el borrador con confirmación sin grabar datos parciales."""
        if self.guardando:
            return
        if self.partidas or any(self.datos[k].get().strip() for k in ("obra","descripcion","cliente")):
            if not messagebox.askyesno("Cancelar proyecto", "¿Desea salir sin guardar los datos ingresados?", parent=self.w):
                return
        self.w.destroy()

    def boton(self, padre, texto_boton, accion):
        # Tk clásico evita estilos nativos que ocultaban el texto del botón.
        """Construye los botones de acción con el estilo compartido del asistente."""
        return tk.Button(padre, text=texto_boton, command=accion,
                         bg="#F8E5E5", fg="#A51F1F", activebackground="#EBCACA",
                         activeforeground="#171717", relief="flat",
                         font=("Segoe UI", 10, "bold"), padx=12, pady=8,
                         cursor="hand2")

    def campo(self, padre, etiqueta, variable):
        """Presenta un campo de captura vinculado a una variable de Tkinter."""
        ttk.Label(padre,text=etiqueta,style='Guia.TLabel').pack(anchor='w',pady=(16,6))
        ttk.Entry(padre,textvariable=variable,style='Guia.TEntry',font=('Segoe UI',11)).pack(fill='x')
    def mostrar(self):
        """Construye la sección actual y mantiene visible el avance mediante nombres de actividades."""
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
        tk.Button(b,text='Cancelar',command=self.cancelar,bg='#FFFFFF',fg='#52606D',relief='flat',font=('Segoe UI',10),padx=14,pady=8).pack(side='left')
        if self.paso: self.boton(b,'Anterior',lambda:self.mover(-1)).pack(side='left',padx=8)
        self.boton_avanzar = tk.Button(b,text='Guardar proyecto' if self.paso==5 else 'Continuar  →',command=self.guardar if self.paso==5 else lambda:self.mover(1),bg=COLOR_PRINCIPAL,fg='white',activebackground='#A51F1F',activeforeground='white',relief='flat',font=('Segoe UI',11,'bold'),padx=20,pady=9)
        self.boton_avanzar.pack(side='right')
        f=ttk.Frame(self.w,padding=24,style='Guia.TFrame'); f.pack(fill='both',expand=True,padx=22,pady=(12,18))
        tk.Label(f,text=['Antecedentes de la obra','Partidas','Análisis de precios unitarios','Cantidades de trabajo','Cotización','Revisión final'][self.paso],bg='white',fg='#171717',font=('Segoe UI',20,'bold')).pack(anchor='w',pady=(0,8))
        tk.Label(f,text=['Identifica el proyecto que deseas presupuestar.','Define los trabajos que forman parte de la obra.','Asocia los recursos y sus consumos.','Define cuánto trabajo se realizará.','Completa los antecedentes comerciales.','Comprueba los datos antes de guardar.'][self.paso],bg='white',fg='#52606D',font=('Segoe UI',10),wraplength=650,justify='left').pack(anchor='w',pady=(0,10))
        if self.paso==0:
            self.campo(f,'Nombre de la obra *',self.datos['obra']); self.campo(f,'Descripción',self.datos['descripcion'])
        elif self.paso in (1,2,3):
            ttk.Label(f,style="Guia.TLabel",text=['','Agregue partidas nuevas o reutilice las existentes.','Configure los recursos de cada partida nueva.','Indique la cantidad de trabajo de cada partida.'][self.paso]).pack(anchor='w')
            self.lista=tk.Listbox(f,height=8,font=('Segoe UI',11),bg='#F8FAFC',fg='#26313D',selectbackground='#F8E5E5',selectforeground='#A51F1F',relief='flat',highlightthickness=1,highlightbackground='#D9DEE5',activestyle='none'); self.lista.pack(fill='both',expand=True,pady=10)
            for p in self.partidas: self.lista.insert('end',f"{p['nombre']} | {p['unidad']} | cantidad: {p['cantidad']} | {'APU existente' if p.get('id') else str(len(p['recursos']))+' recursos'}")
            if len(self.partidas)==1:self.lista.selection_set(0)
            if self.paso==1:
                acciones=tk.Frame(f,bg="white"); acciones.pack(side="bottom",fill="x",before=self.lista)
                self.boton(acciones,'Nueva partida',self.nueva).pack(side='left',padx=(0,8))
                self.boton(acciones,'Usar partida existente',self.existente).pack(side='left',padx=(0,8))
                self.boton(acciones,'Quitar',self.quitar).pack(side='left')
            elif self.paso==2: self.boton(f,'Configurar recursos de partida seleccionada',self.recursos).pack(side='bottom',anchor='w',before=self.lista)
            else: self.boton(f,'Cambiar cantidad',self.cantidad).pack(side='bottom',anchor='w',before=self.lista)
        elif self.paso==4:
            for k,t in [('cliente','Cliente'),('gg','Gastos generales (%)'),('utilidad','Utilidad (%)')]: self.campo(f,t,self.datos[k])
        else:
            directo=sum(p['cantidad']*(p.get('precio',0) if p.get('id') else sum(r['cantidad']*r['precio'] for r in p['recursos'])) for p in self.partidas)
            total=directo*(1+(float(self.datos['gg'].get())+float(self.datos['utilidad'].get()))/100)*1.19
            ttk.Label(f,style="Guia.TLabel",text=f"Obra: {self.datos['obra'].get()}\nCliente: {self.datos['cliente'].get()}\nPartidas: {len(self.partidas)}\nCosto directo estimado: {moneda_cl(directo)}\nTotal estimado con IVA: {moneda_cl(total)}\n\nSe guardará una cotización en elaboración.\nAl aprobarla, seleccione esta obra para traspasar el presupuesto.",justify='left').pack(anchor='w')
    def mover(self,d):
        """Valida la sección actual antes de avanzar o regresar en el flujo."""
        if self.guardando or not 0 <= self.paso+d <= 5: return
        if d>0:
            if self.paso==0:
                try:
                    texto(self.datos['obra'].get(),'Nombre de obra'); texto(self.datos['descripcion'].get(),'Descripción',1000,True,True)
                except ErrorValidacion as e: return self.error(str(e))
            if self.paso==1 and not self.partidas: return self.error('Agregue una partida')
            if self.paso==2 and any(not p.get('id') and not p['recursos'] for p in self.partidas): return self.error('Complete todos los APU')
            if self.paso==4:
                try:
                    texto(self.datos['cliente'].get(),'Cliente')
                    for k, etiqueta in (('gg','Gastos generales'),('utilidad','Utilidad')):
                        # Normaliza la coma decimal antes de mostrar la revisión.
                        valor = numero_entrada(self.datos[k].get(), etiqueta, maximo=1000)
                        self.datos[k].set(str(valor))
                except ErrorValidacion as error:
                    return self.error(str(error))
        self.paso+=d; self.mostrar()
    def error(self,t): messagebox.showerror('SEFEL',t,parent=self.w)
    def preguntar(self,t): return simpledialog.askstring('SEFEL',t,parent=self.w)
    def preguntar_numero(self, campo, padre=None, inicial="", positivo=False, maximo=10**12):
        # Mismo formato decimal en todo el asistente; conserva el texto
        # si requiere corregirlo, y permite cancelar sin modificar la lista.
        """Solicita un valor numérico, valida límites y permite corregir sin perder el formulario."""
        padre = padre or self.w
        while True:
            valor = simpledialog.askstring(campo, campo + " (coma o punto decimal, sin miles)",
                                           initialvalue=inicial, parent=padre)
            if valor is None:
                return None
            try:
                return numero_entrada(valor, campo, positivo, maximo)
            except ErrorValidacion as error:
                messagebox.showerror("Dato inválido", str(error), parent=padre)
                inicial = valor

    def seleccion(self):
        """Obtiene la posición de la partida seleccionada en el borrador."""
        s=self.lista.curselection(); return s[0] if s else None
    def formulario_guiado(self,padre,titulo,especificaciones):
        """Agrupa datos relacionados y conserva los valores ante errores."""
        from .interfaz_profesional import validar_en_campo, validar_formulario
        w=tk.Toplevel(padre); w.title(titulo); w.transient(padre); w.grab_set()
        w.geometry("560x500"); w.minsize(440,420); w._vigilar_sefel=True
        contenido=ttk.Frame(w,padding=18); contenido.pack(fill="both",expand=True)
        ttk.Label(contenido,text=titulo,font=("Segoe UI",16,"bold")).pack(anchor="w",pady=(0,8))
        campos={}; reglas={}; resultado=[]
        for clave,etiqueta,inicial,opciones,regla in especificaciones:
            ttk.Label(contenido,text=etiqueta+" *").pack(anchor="w",pady=(5,1))
            campo=ttk.Combobox(contenido,values=opciones,state="normal") if opciones else ttk.Entry(contenido)
            campo.insert(0,inicial); campo.pack(fill="x",ipady=3)
            campos[clave]=campo; reglas[clave]=regla
            validar_en_campo(campo,regla)
        aviso=tk.Label(contenido,text="",fg="#A51F1F",font=("Segoe UI",10),wraplength=490,justify="left")
        aviso.pack(anchor="w",pady=5)
        iniciales={k:c.get() for k,c in campos.items()}
        def cancelar():
            """Permite abandonar el borrador con confirmación sin grabar datos parciales."""
            if any(c.get()!=iniciales[k] for k,c in campos.items()) and not messagebox.askyesno(
                    "Descartar cambios","¿Salir sin guardar estos datos?",parent=w): return
            w.destroy()
        def aceptar():
            try: resultado.append(validar_formulario(campos,reglas))
            except ErrorValidacion as error:
                aviso.config(text=str(error)); return
            w.destroy()
        barra=ttk.Frame(w,padding=(18,5,18,12)); barra.pack(fill="x",side="bottom")
        self.boton(barra,"Cancelar",cancelar).pack(side="left")
        self.boton(barra,"Guardar",aceptar).pack(side="right")
        w.protocol("WM_DELETE_WINDOW",cancelar)
        w.bind("<Escape>",lambda e:cancelar())
        w.bind("<Return>",lambda e:aceptar())
        next(iter(campos.values())).focus_set()
        padre.wait_window(w)
        if padre.winfo_exists(): padre.grab_set()
        return resultado[0] if resultado else None

    def nueva(self):
        """Incorpora una partida nueva al borrador sin ejecutar todavía escrituras."""
        if len(self.partidas)>=100: return self.error("Máximo 100 partidas.")
        datos=self.formulario_guiado(self.w,"Nueva partida",[
            ("nombre","Nombre de partida","",(),lambda v:texto(v,"Partida")),
            ("unidad","Unidad de medida","",("unidad","m2","m3","ml","kg","gl"),lambda v:texto(v,"Unidad",50))
        ])
        if not datos: return
        n,u=datos["nombre"],datos["unidad"]
        if any(p['nombre'].casefold()==n.casefold() and p['unidad'].casefold()==u.casefold() for p in self.partidas):
            return self.error("La partida ya está incluida.")
        self.partidas.append(dict(nombre=n,unidad=u,cantidad=1,recursos=[]))
        self.mostrar()
    def elegir(self, filas, formato, padre=None):
        """Muestra un selector consultable de elementos existentes."""
        padre = padre or self.w
        if not filas:
            messagebox.showinfo("Seleccionar", "No hay registros disponibles.", parent=padre)
            return None
        w = tk.Toplevel(padre)
        w.title("Seleccionar registro")
        w.geometry("650x380")
        w.transient(padre)
        w.grab_set()
        busqueda=tk.StringVar(w)
        ttk.Label(w,text="Buscar por código o nombre").pack(anchor="w",padx=12,pady=(10,3))
        buscador=ttk.Entry(w,textvariable=busqueda)
        buscador.pack(fill="x",padx=12)
        marco = tk.Frame(w)
        marco.pack(fill="both", expand=True, padx=12, pady=12)
        l = tk.Listbox(marco, font=("Segoe UI", 11), exportselection=False)
        barra = ttk.Scrollbar(marco, orient="vertical", command=l.yview)
        l.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        l.pack(side="left", fill="both", expand=True)
        visibles=[]
        def filtrar(*args):
            l.delete(0,"end"); visibles.clear()
            for r in filas:
                if coincide_busqueda(busqueda.get(),formato(r)):
                    visibles.append(r); l.insert("end",formato(r))
        busqueda.trace_add("write",filtrar); filtrar()
        resultado = []

        def aceptar():
            if not l.curselection():
                messagebox.showwarning("Seleccionar", "Seleccione un registro de la lista.", parent=w)
                return
            resultado.append(visibles[l.curselection()[0]])
            w.destroy()

        acciones = tk.Frame(w)
        acciones.pack(fill="x", padx=12, pady=(0,12))
        self.boton(acciones, "Cancelar", w.destroy).pack(side="left")
        self.boton(acciones, "Seleccionar", aceptar).pack(side="right")
        l.bind("<Double-1>", lambda event: aceptar())
        l.bind("<Return>", lambda event: aceptar())
        buscador.focus_set()
        padre.wait_window(w)
        if padre.winfo_exists():
            padre.grab_set()
        return resultado[0] if resultado else None

    def existente(self):
        """Agrega una partida existente mediante su referencia y cantidad."""
        try:
            filas = api.obtener_partidas_presupuestables()
        except api.ErrorAPI as error:
            return self.error(str(error))
        r = self.elegir([r for r in filas if r[0] not in [p.get("id") for p in self.partidas]],
                        lambda r: f"{r[1]} | {r[2]}")
        if r and len(self.partidas) >= 100:
            return self.error("Máximo 100 partidas.")
        if r:
            self.partidas.append(dict(id=r[0],nombre=r[2],unidad=r[3],precio=r[4],cantidad=1))
            self.mostrar()

    def quitar(self):
        """Quita la partida seleccionada del borrador después de confirmar."""
        i=self.seleccion()
        if i is None: return self.error('Seleccione una partida.')
        if not messagebox.askyesno("Quitar partida","¿Quitar esta partida y sus recursos del proyecto?",parent=self.w): return
        self.partidas.pop(i); self.mostrar()
    def cantidad(self):
        """Permite corregir la cantidad de una partida antes del guardado definitivo."""
        i=self.seleccion()
        if i is None: return self.error('Seleccione una partida.')
        if i is not None:
            n=self.preguntar_numero('Cantidad de trabajo', inicial=str(self.partidas[i]['cantidad']), positivo=True, maximo=10**9)
            if n is not None:
                self.partidas[i]['cantidad']=n
                self.mostrar()
                self.lista.selection_set(i)
    def recursos(self):
        """Construye el editor de consumos del APU de la partida seleccionada."""
        from copy import deepcopy
        i=self.seleccion()
        if i is None:return self.error("Seleccione una partida.")
        p=self.partidas[i]
        if p.get("id"):return self.error("Esta partida ya tiene APU. Puede editarlo en el módulo APU.")
        borrador=deepcopy(p["recursos"])
        w=tk.Toplevel(self.w); w.title("Recursos del APU"); w.geometry("760x460")
        w.minsize(620,360); w.transient(self.w); w.grab_set(); w._vigilar_sefel=True
        tk.Label(w,text=p["nombre"],font=("Segoe UI",15,"bold"),fg=COLOR_PRINCIPAL).pack(anchor="w",padx=18,pady=12)
        marco=ttk.Frame(w,padding=12); marco.pack(fill="both",expand=True)
        l=tk.Listbox(marco,font=("Segoe UI",10),exportselection=False)
        barra=ttk.Scrollbar(marco,command=l.yview); l.configure(yscrollcommand=barra.set)
        barra.pack(side="right",fill="y"); l.pack(side="left",fill="both",expand=True)
        total=tk.StringVar(w)
        ttk.Label(w,textvariable=total,font=("Segoe UI",11,"bold")).pack(anchor="w",padx=18,pady=4)
        def refrescar():
            l.delete(0,"end")
            for r in borrador:
                l.insert("end",f"{r['nombre']} | {r['cantidad']:g} × {moneda_cl(r['precio'])} = {moneda_cl(r['cantidad']*r['precio'])}")
            total.set("Costo directo unitario: "+moneda_cl(sum(r["cantidad"]*r["precio"] for r in borrador)))
        def agregar(nuevo):
            if len(borrador)>=200:
                return messagebox.showerror("Recursos","Máximo 200 recursos por APU.",parent=w)
            try:
                if nuevo:
                    r=self.formulario_guiado(w,"Nuevo recurso",[
                        ("nombre","Nombre","",(),lambda v:texto(v,"Recurso")),
                        ("categoria","Categoría","Material",("Material","Equipo","Mano de obra","Subcontrato"),lambda v:texto(v,"Categoría",100)),
                        ("unidad","Unidad","",("unidad","kg","m2","m3","ml","hora","día"),lambda v:texto(v,"Unidad",50)),
                        ("precio","Precio unitario (sin miles)","",(),lambda v:numero_entrada(v,"Precio unitario")),
                        ("cantidad","Consumo por unidad de partida","1",(),lambda v:numero_entrada(v,"Consumo",True,10**9))
                    ])
                    if r is None:return
                else:
                    x=self.elegir([r for r in api.obtener_recursos_activos() if r[0] not in [a.get("id") for a in borrador]],
                        lambda r:f"{r[1]} | {r[2]} | {moneda_cl(r[5])}",padre=w)
                    if not x:return
                    q=self.preguntar_numero("Consumo por unidad de partida",padre=w,inicial="1",positivo=True,maximo=10**9)
                    if q is None:return
                    r=dict(id=x[0],nombre=x[2],unidad=x[4],precio=x[5],cantidad=q)
                if any(a["nombre"].casefold()==r["nombre"].casefold() and a.get("unidad","").casefold()==r.get("unidad","").casefold() for a in borrador):
                    raise ErrorValidacion("El recurso ya está incluido en la partida.")
                borrador.append(r); refrescar()
            except (ErrorValidacion,api.ErrorAPI) as error:
                messagebox.showerror("Revise los datos",str(error),parent=w)
            finally:
                if w.winfo_exists():w.grab_set()
        def editar():
            if not l.curselection():return messagebox.showwarning("Recursos","Seleccione un recurso.",parent=w)
            j=l.curselection()[0]
            q=self.preguntar_numero("Consumo",padre=w,inicial=str(borrador[j]["cantidad"]),positivo=True,maximo=10**9)
            if q is not None:borrador[j]["cantidad"]=q;refrescar();l.selection_set(j)
        def quitar():
            """Quita la partida seleccionada del borrador después de confirmar."""
            if not l.curselection():return messagebox.showwarning("Recursos","Seleccione un recurso para quitar.",parent=w)
            j=l.curselection()[0]
            if messagebox.askyesno("Quitar recurso",f"¿Quitar {borrador[j]['nombre']}?",parent=w):
                borrador.pop(j);refrescar()
        def cancelar():
            """Permite abandonar el borrador con confirmación sin grabar datos parciales."""
            if borrador!=p["recursos"] and not messagebox.askyesno("Descartar cambios","¿Descartar las modificaciones de este APU?",parent=w):return
            w.destroy()
        def aplicar():
            if not borrador:return messagebox.showwarning("Recursos","Agregue al menos un recurso al APU.",parent=w)
            p["recursos"]=borrador;w.destroy()
        acciones=ttk.Frame(w,padding=10);acciones.pack(fill="x")
        for titulo,accion in (("Reutilizar",lambda:agregar(False)),("Nuevo",lambda:agregar(True)),("Editar consumo",editar),("Quitar",quitar)):
            self.boton(acciones,titulo,accion).pack(side="left",padx=3)
        self.boton(acciones,"Aplicar",aplicar).pack(side="right",padx=3)
        self.boton(acciones,"Cancelar",cancelar).pack(side="right",padx=3)
        w.protocol("WM_DELETE_WINDOW",cancelar);l.bind("<Double-1>",lambda e:editar())
        refrescar();self.w.wait_window(w)
        if self.w.winfo_exists():
            self.w.grab_set();self.mostrar();self.lista.selection_set(i)
    def guardar(self):
        """Envía el borrador completo al servidor; solo informa éxito tras la respuesta."""
        if self.guardando: return
        from .interfaz_profesional import advertir_similar
        try:
            if not advertir_similar(self.w,self.datos["obra"].get(),api.obtener_obras(),1,etiqueta="obra"):
                return
        except api.ErrorAPI as error:
            self.error(str(error));return
        if (float(self.datos["gg"].get())>100 or float(self.datos["utilidad"].get())>100) and not messagebox.askyesno("Porcentajes elevados","Los gastos generales o la utilidad superan el 100 %. ¿Continuar?",parent=self.w):return
        self.guardando = True
        self.boton_avanzar.config(state="disabled")
        try:
            r=api.crear_proyecto_guiado(proyecto(dict({k:v.get() for k,v in self.datos.items()},partidas=self.partidas)))
        except (api.ErrorAPI,ErrorValidacion) as e:
            self.error(str(e))
            return
        finally:
            self.guardando = False
            if self.w.winfo_exists(): self.boton_avanzar.config(state="normal")
        messagebox.showinfo('Proyecto guardado',f"Obra OBR-{r['obra']:06d}\nCotización COT-{r['cotizacion']:06d}\nAbra Cotizaciones para emitir y aprobar.",parent=self.w)
        self.w.destroy()
        self.actualizar()
