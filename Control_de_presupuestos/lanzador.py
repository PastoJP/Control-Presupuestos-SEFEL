"""Inicio gráfico para servidor y cliente, con comprobación de los tres servicios."""
import ipaddress
import os
from pathlib import Path
import queue
import socket
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
from conexion_inicio import preparar_conexion, ErrorArranque

ROOT=Path(__file__).resolve().parent
CONFIG=Path(os.environ.get("LOCALAPPDATA",Path.home()))/"SEFEL"/"conexion.json"

def direccion_local():
    # Consulta las interfaces sin enviar tráfico de aplicación.
    """Busca una IPv4 de la máquina sin enviar datos de aplicación a otros servicios."""
    try:
        return next(a for a in socket.gethostbyname_ex(socket.gethostname())[2] if not a.startswith(("127.","169.254.")))
    except (OSError,StopIteration):
        return "127.0.0.1"

def main():
    """Presenta las opciones de conexión para iniciar el servidor o conectarse como cliente."""
    servidor="--cliente" not in sys.argv
    v=tk.Tk(); v.title("SEFEL | Conexión segura"); v.geometry("600x440"); v.resizable(True,False)
    tk.Label(v,text="SEFEL",bg="#C62828",fg="white",font=("Arial",22,"bold"),pady=14).pack(fill="x")
    ttk.Label(v,text="Iniciar servidor central" if servidor else "Conectar a servidor existente",font=("Arial",16,"bold")).pack(pady=(18,8))
    ttk.Label(v,text="Los datos se guardan en este PC servidor." if servidor else "Conéctese al PC que guarda la base central.",wraplength=540).pack()
    config={}
    try:
        datos=json.loads(CONFIG.read_text(encoding="utf-8"))
        if isinstance(datos,dict):
            config={k:v for k,v in datos.items() if isinstance(v,str)}
    except (OSError,ValueError): pass
    host=tk.StringVar(value=direccion_local() if servidor else config.get("host","127.0.0.1"))
    cert=tk.StringVar(value=str(ROOT/"certificado_SEFEL.pem") if servidor else config.get("cert",str(ROOT/"certificado_SEFEL.pem")))
    red=tk.BooleanVar(value=False)
    ttk.Label(v,text="Dirección IPv4 del servidor").pack(pady=(14,2))
    entrada=ttk.Entry(v,textvariable=host,width=32); entrada.pack()
    if servidor:
        ttk.Checkbutton(v,text="Permitir conexión desde otros computadores de la red",variable=red).pack(pady=8)
        ttk.Label(v,text="Las cuentas de demostración solo se admiten en el PC servidor.",wraplength=520).pack()
        ttk.Label(v,text="Se abrirá la consola del servidor. Déjela abierta durante el uso.",wraplength=520).pack(pady=(4,0))
    else:
        fila=ttk.Frame(v); fila.pack(pady=12)
        ttk.Entry(fila,textvariable=cert,width=53).pack(side="left")
        ttk.Button(fila,text="Certificado…",command=lambda:cert.set(filedialog.askopenfilename(title="Certificado público del servidor",filetypes=[("Certificado PEM","*.pem")]) or cert.get())).pack(side="left",padx=3)
    mensaje=tk.StringVar(value="Listo para conectar mediante HTTPS.")
    ttk.Label(v,textvariable=mensaje,wraplength=530,justify="center").pack(pady=10)
    progreso=ttk.Progressbar(v,mode="indeterminate",length=380); progreso.pack(pady=5)
    cola=queue.Queue()
    def iniciar():
        """Valida dirección y certificado, prepara el entorno e inicia la conexión con los tres servicios."""
        try:
            ip=str(ipaddress.IPv4Address(host.get().strip()))
            if ip=="0.0.0.0" or ipaddress.ip_address(ip).is_multicast: raise ValueError()
        except ValueError:
            messagebox.showwarning("Dirección","Introduzca una IPv4 válida, por ejemplo 192.168.1.10.",parent=v); return
        if servidor and not red.get(): ip="127.0.0.1"
        if not servidor and not Path(cert.get()).is_file():
            messagebox.showwarning("Certificado","Seleccione certificado_SEFEL.pem entregado por el administrador.",parent=v);return
        env=dict(os.environ,SEFEL_TLS="1",SEFEL_HOST="127.0.0.1" if servidor else ip,
                 SEFEL_CERTIFICADO=cert.get())
        env["SEFEL_HOSTS"]="localhost,127.0.0.1,"+ip
        env["SEFEL_BIND"]="0.0.0.0" if servidor and red.get() else "127.0.0.1"
        boton.configure(state="disabled"); progreso.start(12); mensaje.set("Comprobando autenticación, catálogo y gestión...")
        def trabajo():
            """Comprueba los servicios y solo abre la aplicación cuando todos responden correctamente."""
            try:
                # Comprobación HTTPS en el propio lanzador: valida los tres
                # estados en una misma ronda y no ignora el cierre del supervisor.
                listo=preparar_conexion(env, servidor, ROOT)
                if not listo:
                    cola.put((False,"No se verificaron los tres servicios. Compruebe la consola y servidor_inicio.log, IP, certificado y red.")); return
                if not servidor:
                    try:
                        CONFIG.parent.mkdir(parents=True,exist_ok=True)
                        CONFIG.write_text(json.dumps({"host":ip,"cert":cert_ruta}),encoding="utf-8")
                    except OSError: pass
                # Conserva el intérprete escogido por el usuario; no cambia a otro ejecutable.
                subprocess.Popen([sys.executable,str(ROOT/"app.py")],cwd=ROOT,env=env)
                cola.put((True,"Conexión verificada. Abriendo SEFEL..."))
            except ErrorArranque as error:
                cola.put((False,str(error)))
            except OSError:
                cola.put((False,"No fue posible iniciar el programa. Revise la instalación. Si hay una alerta de seguridad, deténgase."))
        cert_ruta=cert.get()
        def revisar():
            """Actualiza el estado de conexión en el hilo gráfico y permite reintentar si falla."""
            try: ok,m=cola.get_nowait()
            except queue.Empty: v.after(150,revisar);return
            progreso.stop(); mensaje.set(m)
            if ok: v.after(900,v.destroy)
            else: boton.configure(state="normal")
        threading.Thread(target=trabajo,daemon=True).start(); v.after(150,revisar)
    boton=ttk.Button(v,text="Iniciar SEFEL" if servidor else "Conectar y abrir",command=iniciar)
    boton.pack(pady=7)
    v.mainloop()
if __name__=="__main__": main()
