"""Entrada de SEFEL.exe: prepara la conexión guardada y abre el acceso.

El usuario normal no selecciona un servidor ni instala componentes. La
configuración de red y la recuperación local son acciones explícitas.
"""
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from configuracion_inicio import (Preferencia, leer, guardar, preparar,
                                  ABRIR_CONFIGURACION, ABRIR_RECUPERACION)
from procesos_gui import abrir_python, registrar_error
from sefel.bloqueo_archivos import bloquear
from sesion_gui import ejecutar_sesion
from lanzador import direccion_local

ROOT = Path(__file__).resolve().parent
ROJO = "#C62828"
FONDO = "#F4F5F7"


class Inicio:
    def __init__(self, ventana, raiz):
        self.v = ventana
        self.raiz = raiz
        self.ocupado = False
        self.cola = queue.Queue()
        self.preferencia = Preferencia()
        ventana.title("SEFEL | Inicio")
        ventana.configure(bg=FONDO)
        ventana.minsize(600, 430)
        ancho, alto = 660, 510
        ventana.geometry(f"{ancho}x{alto}+{max(0,(ventana.winfo_screenwidth()-ancho)//2)}+{max(0,(ventana.winfo_screenheight()-alto)//2)}")
        tk.Label(ventana, text="SEFEL", font=("Segoe UI", 26, "bold"),
                 bg=ROJO, fg="white", pady=15).pack(fill="x")
        self.cuerpo = ttk.Frame(ventana, padding=24)
        self.cuerpo.pack(fill="both", expand=True)
        ventana.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.v.after(100, self.revisar)
        self.v.after(50, self.iniciar_guardado)

    def limpiar(self):
        for widget in self.cuerpo.winfo_children():
            widget.destroy()

    def mostrar(self):
        self.v.deiconify()
        self.v.lift()

    def cerrar(self):
        if self.ocupado:
            messagebox.showinfo("SEFEL", "Espere a que termine la operación en curso.", parent=self.v)
        else:
            self.v.destroy()

    def progreso(self, texto):
        self.limpiar()
        self.mensaje = tk.StringVar(value=texto)
        ttk.Label(self.cuerpo, text="Control de presupuestos y gastos", font=("Segoe UI", 15, "bold")).pack(pady=(30, 15))
        ttk.Label(self.cuerpo, textvariable=self.mensaje, wraplength=530, justify="center").pack(pady=15)
        self.barra = ttk.Progressbar(self.cuerpo, mode="indeterminate", length=360)
        self.barra.pack(pady=10)
        self.barra.start(12)

    def iniciar_guardado(self):
        if self.ocupado:
            return
        try:
            self.preferencia = leer(self.raiz)
        except (OSError, ValueError) as error:
            self.error(str(error))
            return
        self.iniciar()

    def iniciar(self):
        if self.ocupado:
            return
        self.ocupado = True
        self.progreso("Preparando conexión segura…")
        p = self.preferencia
        def trabajo():
            try:
                modo, env = preparar(self.raiz, p)
                codigo = ejecutar_sesion(self.raiz, modo, env,
                    lambda m: self.cola.put(("estado", m)),
                    lambda: self.cola.put(("ocultar", None)),
                    lambda: self.cola.put(("mostrar", None)))
            except Exception as error:
                registrar_error(error)
                detalle = str(error) if isinstance(error, (RuntimeError, OSError, ValueError)) else (
                    f"No se completó el inicio ({type(error).__name__}). Revise inicio_gui.log y los registros del servidor.")
                if p.modo == "remoto":
                    detalle = ("No se pudo establecer la conexión con el equipo configurado. Revise su dirección, "
                               "certificado y que SEFEL siga abierto en ese equipo. No se iniciará una base local.")
                self.cola.put(("error", detalle))
            else:
                self.cola.put(("fin", codigo))
        threading.Thread(target=trabajo, daemon=True).start()

    def error(self, detalle):
        self.mostrar()
        self.limpiar()
        ttk.Label(self.cuerpo, text="No se pudo abrir SEFEL", font=("Segoe UI", 15, "bold")).pack(pady=(15, 12))
        ttk.Label(self.cuerpo, text=detalle, wraplength=540, justify="left").pack(pady=8)
        ttk.Button(self.cuerpo, text="Volver a intentar", command=self.iniciar_guardado).pack(pady=7)
        ttk.Button(self.cuerpo, text="Configuración de conexión", command=self.configurar).pack(pady=5)
        ttk.Button(self.cuerpo, text="Cerrar", command=self.cerrar).pack(pady=5)

    def configurar(self):
        """No cambia bases ni arranca un servidor sin confirmar la selección."""
        self.mostrar()
        self.limpiar()
        self.v.minsize(600, 560)
        self.v.geometry("680x610")
        ttk.Label(self.cuerpo, text="Configuración de conexión", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(self.cuerpo, text="Se configura una vez por equipo. El próximo inicio será automático.", wraplength=580).pack(anchor="w", pady=(4, 8))
        p = self.preferencia
        modo = tk.StringVar(value=p.modo if p.modo in ("local", "compartido", "remoto") else "local")
        host = tk.StringVar(value=p.host if p.modo != "local" else direccion_local())
        cert = tk.StringVar(value=str(self.raiz / p.certificado) if p.certificado else "")
        for etiqueta, valor in (("Usar SEFEL solo en este computador", "local"),
                               ("Compartir los datos de este equipo con otros computadores", "compartido"),
                               ("Conectarme a los datos de otro computador", "remoto")):
            ttk.Radiobutton(self.cuerpo, text=etiqueta, variable=modo, value=valor).pack(anchor="w", pady=3)
        formulario = ttk.Frame(self.cuerpo)
        formulario.pack(fill="x", pady=8)
        ip_label = ttk.Label(formulario, text="IPv4 del equipo que guarda los datos")
        ip_label.pack(anchor="w")
        ip_entrada = ttk.Entry(formulario, textvariable=host, width=35)
        ip_entrada.pack(anchor="w", pady=(2, 6))
        fila = ttk.Frame(formulario)
        ttk.Label(fila, text="Certificado público del equipo remoto (.pem)").pack(anchor="w")
        linea = ttk.Frame(fila); linea.pack(fill="x")
        ttk.Entry(linea, textvariable=cert).pack(side="left", fill="x", expand=True)
        def elegir():
            ruta = filedialog.askopenfilename(parent=self.v, title="Certificado público del servidor", filetypes=[("Certificado PEM", "*.pem")])
            if ruta: cert.set(ruta)
        ttk.Button(linea, text="Seleccionar…", command=elegir).pack(side="right", padx=(5, 0))
        ayuda = tk.StringVar()
        ayuda_label = ttk.Label(self.cuerpo, textvariable=ayuda, wraplength=575, justify="left")
        ayuda_label.pack(anchor="w", pady=(0, 8))
        def actualizar(*_):
            if modo.get() == "local":
                formulario.pack_forget()
                ayuda.set("Solo este computador tendrá acceso a los datos locales.")
            else:
                formulario.pack(before=ayuda_label, fill="x", pady=8)
                if modo.get() == "remoto":
                    fila.pack(fill="x")
                    ayuda.set("Use el certificado público recibido por un medio confiable y guárdelo en una ubicación permanente.")
                else:
                    fila.pack_forget()
                    ayuda.set("Mantenga SEFEL abierto para los demás equipos. Comparta certificado_SEFEL.pem, nunca la carpeta privada. Configure solo en una red de confianza.")
        modo.trace_add("write", actualizar)
        barra = ttk.Frame(self.cuerpo); barra.pack(side="bottom", fill="x", pady=(8, 0))
        def aplicar():
            if modo.get() != p.modo and (self.raiz / "servidor.db").is_file():
                if not messagebox.askyesno("Cambiar conexión", "El cambio de equipo no traslada ni mezcla tus datos. ¿Continuar?", parent=self.v):
                    return
            try:
                self.preferencia = guardar(self.raiz, Preferencia(modo.get(), host.get(), cert.get()))
            except (ValueError, OSError) as error:
                messagebox.showwarning("SEFEL", str(error), parent=self.v)
                return
            self.iniciar()
        ttk.Button(barra, text="Guardar y abrir SEFEL", command=aplicar).pack(side="left")
        ttk.Button(barra, text="Cancelar", command=self.iniciar_guardado).pack(side="left", padx=8)
        ttk.Button(barra, text="Cerrar", command=self.cerrar).pack(side="right")
        # Recuperación offline sigue siendo mantenimiento del operador local,
        # no una operación de la cuenta remota ni una ruta a datos remotos.
        if p.modo != "remoto":
            ttk.Button(self.cuerpo, text="Mantenimiento local y recuperación…", command=self.recuperar).pack(anchor="w", pady=5)
        actualizar()

    def recuperar(self):
        if self.ocupado or self.preferencia.modo == "remoto":
            return
        if not messagebox.askyesno("Mantenimiento local", "Solo para el responsable de este equipo, con acceso autorizado a sus archivos. "
                                  "Cierre las demás sesiones antes de restaurar una copia. ¿Continuar?", parent=self.v):
            self.configurar(); return
        self.ocupado = True
        self.progreso("Abriendo mantenimiento local…")
        try:
            proceso = abrir_python(self.raiz, "inicio_modo_gui.py", ("respaldos",))
        except (OSError, RuntimeError) as error:
            self.ocupado = False
            self.error(str(error)); return
        self.v.withdraw()
        def esperar():
            self.cola.put(("mantenimiento", proceso.wait()))
        threading.Thread(target=esperar, daemon=True).start()

    def revisar(self):
        try:
            while True:
                tipo, valor = self.cola.get_nowait()
                if tipo == "estado": self.mensaje.set(valor)
                elif tipo == "ocultar": self.v.withdraw()
                elif tipo == "mostrar": self.mostrar()
                else:
                    self.ocupado = False
                    self.barra.stop()
                    if tipo == "error": self.error(valor)
                    elif tipo == "mantenimiento":
                        if valor: self.error("No se completó el mantenimiento. Consulte inicio_gui.log.")
                        else: self.iniciar_guardado()
                    elif valor == ABRIR_CONFIGURACION: self.configurar()
                    elif valor == ABRIR_RECUPERACION: self.recuperar()
                    else: self.v.destroy(); return
        except queue.Empty:
            self.v.after(100, self.revisar)


def main(raiz=ROOT):
    ventana = tk.Tk()
    ventana.withdraw()
    try:
        # Evita iniciar dos supervisores desde esta misma copia de SEFEL.
        with bloquear(raiz, "escritorio"):
            Inicio(ventana, raiz)
            ventana.deiconify()
            ventana.mainloop()
    except (OSError, RuntimeError) as error:
        messagebox.showwarning("SEFEL", "No se pudo abrir esta copia de SEFEL. Si ya está abierta, vuelva a su ventana. "
                               "Si no, revise el acceso a la carpeta.", parent=ventana)
        ventana.destroy()


if __name__ == "__main__":
    main()
