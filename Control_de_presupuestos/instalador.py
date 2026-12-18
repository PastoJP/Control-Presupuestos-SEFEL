"""Instalación asistida de dependencias y accesos directos para Windows."""
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox
ROOT=Path(__file__).resolve().parent

def main():
    v=tk.Tk(); v.title("Instalar SEFEL 3.1.2"); v.geometry("640x350")
    tk.Label(v,text="SEFEL | Instalación",bg="#C62828",fg="white",font=("Arial",19,"bold"),pady=14).pack(fill="x")
    ttk.Label(v,text="Prepare el programa para este computador.",font=("Arial",13,"bold")).pack(pady=16)
    ttk.Label(v,text="Se instalarán las dependencias en un entorno aislado. La base existente no se modifica. Mantenga esta carpeta en una ubicación permanente.",wraplength=560).pack()
    accesos=tk.BooleanVar(value=True); ttk.Checkbutton(v,text="Crear accesos directos en escritorio y menú Inicio",variable=accesos).pack(pady=10)
    estado=tk.StringVar(value="Listo para instalar."); ttk.Label(v,textvariable=estado,wraplength=550).pack(pady=10)
    p=ttk.Progressbar(v,length=420,mode="indeterminate"); p.pack()
    cola=queue.Queue()
    def comenzar():
        if sys.version_info<(3,12):
            messagebox.showerror("Python","Instale Python 3.12 o posterior antes de continuar.",parent=v); return
        boton.configure(state="disabled"); p.start(); crear=accesos.get()
        def trabajo():
            try:
                flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
                python=ROOT/".venv"/"Scripts"/"python.exe"
                if not python.exists():
                    cola.put(("progreso","Creando entorno virtual..."))
                    subprocess.run([sys.executable,"-m","venv",str(ROOT/".venv")],check=True,cwd=ROOT,creationflags=flags)
                cola.put(("progreso","Instalando dependencias. Puede tardar varios minutos..."))
                with (ROOT/"instalacion.log").open("w",encoding="utf-8") as log:
                    subprocess.run([str(python),"-m","pip","install","-r","requirements.txt"],check=True,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=flags)
                if crear:
                    cola.put(("progreso","Creando accesos directos..."))
                    subprocess.run(["powershell.exe","-NoProfile","-ExecutionPolicy","Bypass","-File",str(ROOT/"crear_accesos.ps1")],check=True,creationflags=flags)
                cola.put(("ok","Instalación completada. Use SEFEL - Servidor o SEFEL - Cliente."))
            except (OSError,subprocess.CalledProcessError):
                cola.put(("error","No se completó la instalación. Revise instalacion.log o vuelva a intentar."))
        def revisar():
            try: tipo,m=cola.get_nowait()
            except queue.Empty: v.after(200,revisar);return
            estado.set(m)
            if tipo=="progreso": v.after(200,revisar)
            else: p.stop(); boton.configure(state="normal")
        threading.Thread(target=trabajo,daemon=True).start(); v.after(200,revisar)
    boton=ttk.Button(v,text="Instalar",command=comenzar); boton.pack(pady=15)
    v.mainloop()
if __name__=="__main__": main()
