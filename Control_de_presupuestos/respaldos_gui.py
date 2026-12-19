"""Ventana de mantenimiento que reutiliza el cifrado y las comprobaciones existentes."""
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from pathlib import Path

import respaldos as bd
from procesos_gui import registrar_error


def main():
    ventana = tk.Tk()
    ventana.title("SEFEL | Respaldos y recuperación")
    ventana.geometry("720x560")
    ventana.minsize(630, 520)
    tk.Label(ventana, text="SEFEL | Respaldos y recuperación", bg="#C62828",
             fg="white", font=("Segoe UI", 19, "bold"), pady=18).pack(fill="x")
    cuerpo = ttk.Frame(ventana, padding=24)
    cuerpo.pack(fill="both", expand=True)
    estado = tk.StringVar()
    resultado = tk.StringVar(value="Seleccione una operación de mantenimiento.")
    ttk.Label(cuerpo, textvariable=estado, wraplength=600).pack(anchor="w", pady=(0, 10))
    controles = []
    cola = queue.Queue()
    ocupado = False

    def actualizar():
        existe = bd.BASE_DATOS.is_file()
        estado.set("Base central disponible." if existe else
                   "Todavía no existe la base central. Inicie SEFEL Servidor primero o restaure un respaldo compatible.")
        for boton, necesita_base in controles:
            boton.configure(state="normal" if existe or not necesita_base else "disabled")

    def cerrar():
        if ocupado:
            messagebox.showinfo("SEFEL", "Espere a que termine la operación para no interrumpirla.", parent=ventana)
        else:
            ventana.destroy()

    def realizar(operacion):
        nonlocal ocupado
        if ocupado:
            return
        ocupado = True
        for boton, _ in controles:
            boton.configure(state="disabled")
        resultado.set("Procesando. No cierre esta ventana…")
        progreso.start(12)
        def trabajo():
            try:
                cola.put((True, operacion()))
            except Exception as error:
                registrar_error(error)
                detalle = str(error) if isinstance(error, (ValueError, RuntimeError, OSError)) else (
                    f"No se completó la operación ({type(error).__name__}). Consulte inicio_gui.log.")
                cola.put((False, detalle))
        threading.Thread(target=trabajo, daemon=True).start()

    def crear(cifrado=True):
        if not cifrado and simpledialog.askstring(
                "Respaldo sin cifrar", "Esta copia no tendrá cifrado. Escriba CONFIRMAR para continuar:",
                parent=ventana) != "CONFIRMAR":
            return
        def operacion():
            ruta = bd.crear_respaldo_protegido() if cifrado else bd.crear_respaldo()
            return "Respaldo creado y verificado correctamente.\n" + str(ruta)
        realizar(operacion)

    def verificar():
        def operacion():
            bd.exigir_base_central()
            if not bd.verificar_integridad(bd.BASE_DATOS):
                raise RuntimeError("La base central no superó la comprobación de integridad.")
            return "Integridad de la base central: correcta."
        realizar(operacion)

    def restaurar():
        try:
            carpeta = bd.carpeta_cifrada(crear=False)
        except (RuntimeError, OSError, ValueError) as error:
            messagebox.showerror("SEFEL", str(error), parent=ventana)
            return
        inicial = carpeta if carpeta and carpeta.is_dir() else bd.CARPETA_RESPALDOS
        archivo = filedialog.askopenfilename(parent=ventana, title="Seleccione un respaldo",
            initialdir=str(inicial if inicial.is_dir() else Path.home()),
            filetypes=[("Respaldos SEFEL", "*.sefel *.db"), ("Respaldo cifrado", "*.sefel"), ("SQLite", "*.db")])
        if not archivo:
            return
        ruta = Path(archivo)
        if ruta.suffix.lower() not in (".sefel", ".db"):
            messagebox.showwarning("SEFEL", "Seleccione un archivo .sefel o .db.", parent=ventana)
            return
        if simpledialog.askstring("Confirmar restauración",
                "Cierre todas las aplicaciones SEFEL y detenga el servidor. Esta operación reemplazará la base actual.\n"
                "Se conservará una copia previa si existe.\nEscriba RESTAURAR para continuar:",
                parent=ventana) != "RESTAURAR":
            return
        def operacion():
            previo = bd.recuperar_protegido(ruta) if ruta.suffix.lower() == ".sefel" else bd.recuperar_base(ruta)
            return "Base restaurada correctamente. Inicie el servidor nuevamente." + (
                "\nCopia previa: " + str(previo) if previo else "")
        realizar(operacion)

    def accion(texto, funcion, necesita_base=True):
        boton = ttk.Button(cuerpo, text=texto, command=funcion)
        boton.pack(fill="x", pady=5, ipady=5)
        controles.append((boton, necesita_base))

    accion("Crear respaldo cifrado (recomendado)", crear)
    accion("Restaurar respaldo", restaurar, False)
    accion("Verificar integridad de la base", verificar)
    accion("Crear respaldo SQLite sin cifrar", lambda: crear(False))
    progreso = ttk.Progressbar(cuerpo, mode="indeterminate")
    progreso.pack(fill="x", pady=(15, 8))
    ttk.Label(cuerpo, textvariable=resultado, wraplength=625, justify="left").pack(fill="x")
    ttk.Button(cuerpo, text="Volver al inicio", command=cerrar).pack(side="bottom", pady=5)

    def revisar():
        nonlocal ocupado
        try:
            ok, texto = cola.get_nowait()
        except queue.Empty:
            pass
        else:
            ocupado = False
            progreso.stop()
            actualizar()
            resultado.set(texto)
            (messagebox.showinfo if ok else messagebox.showerror)("SEFEL", texto, parent=ventana)
        ventana.after(150, revisar)

    actualizar()
    ventana.after(150, revisar)
    ventana.protocol("WM_DELETE_WINDOW", cerrar)
    ventana.mainloop()
