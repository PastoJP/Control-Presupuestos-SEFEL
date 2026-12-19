"""Punto de entrada de Instalar.bat para SEFEL 3.1.6.

Coordina el asistente gráfico y el selector, dentro de la misma carpeta
del proyecto. No modifica la configuración del antivirus ni inicia la
aplicación sin elección explícita del usuario.
"""
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import messagebox, ttk

ROOT = Path(__file__).resolve().parent
APP_ROOT = ROOT
MARCA = ".sefel-preparacion-316.json"
VERSION = "3.1.6"


def cargar_preparacion(raiz):
    """Carga exclusivamente el asistente de la aplicación actual."""
    ruta = raiz / "instalador.py"
    spec = importlib.util.spec_from_file_location("preparacion_sefel_316", ruta)
    if spec is None or spec.loader is None or not ruta.is_file():
        raise RuntimeError("Faltan archivos de SEFEL. Extraiga todas las carpetas del ZIP.")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def datos_preparacion(raiz):
    """Identifica la preparación funcional; no representa un análisis antivirus."""
    return {
        "version": VERSION,
        "carpeta": str(raiz.resolve()),
        "dependencias_sha256": sha256((raiz / "requirements-windows.lock").read_bytes()).hexdigest(),
    }


def entorno_completo(raiz):
    """Los archivos mínimos del entorno deben existir antes de ofrecer abrir."""
    return all((raiz / ruta).is_file() for ruta in (
        ".venv/pyvenv.cfg",
        ".venv/Scripts/python.exe",
        ".venv/Scripts/pythonw.exe",
        "lanzador.py",
    ))


def instalacion_lista(raiz):
    """Un resultado anterior no se reutiliza tras mover la carpeta o cambiar el lock."""
    if not entorno_completo(raiz):
        return False
    try:
        anterior = json.loads((raiz / MARCA).read_text(encoding="utf-8"))
        return anterior == datos_preparacion(raiz)
    except (OSError, ValueError):
        return False


def guardar_preparacion(raiz):
    """Publica la confirmación solo después del resultado exitoso del asistente."""
    if not entorno_completo(raiz):
        raise RuntimeError("El entorno está incompleto. Vuelva a preparar SEFEL.")
    contenido = datos_preparacion(raiz)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                         dir=raiz, prefix=".preparacion-",
                                         suffix=".tmp", delete=False) as archivo:
            temporal = Path(archivo.name)
            json.dump(contenido, archivo, ensure_ascii=False)
        os.replace(temporal, raiz / MARCA)
    finally:
        if temporal:
            temporal.unlink(missing_ok=True)


def comando_apertura(raiz, modo):
    """Únicamente se usan las entradas documentadas de SEFEL 3.1.6."""
    if not instalacion_lista(raiz):
        raise RuntimeError("Primero debe completar la instalación.")
    if modo in ("servidor", "cliente"):
        comando = [str(raiz / ".venv/Scripts/pythonw.exe"), str(raiz / "lanzador.py")]
        if modo == "cliente":
            comando.append("--cliente")
        return comando
    if modo == "respaldos":
        return [str(raiz / ".venv/Scripts/python.exe"), str(raiz / "respaldos.py")]
    raise ValueError("Modo de apertura desconocido.")


def selector(raiz):
    """Muestra las opciones solo si el usuario ya preparó SEFEL."""
    v = tk.Tk()
    v.title("SEFEL | Inicio")
    v.geometry("600x400")
    v.minsize(570, 365)
    v.configure(bg="#F4F5F7")
    tk.Label(v, text="SEFEL  |  Control de presupuestos", bg="#C62828", fg="white",
             font=("Segoe UI", 18, "bold"), pady=18).pack(fill="x")
    cuerpo = ttk.Frame(v, padding=(24, 20))
    cuerpo.pack(fill="both", expand=True)
    ttk.Label(cuerpo, text="¿Cómo desea abrir SEFEL?", font=("Segoe UI", 16, "bold")).pack(anchor="w")

    def abrir(modo):
        # La conexión, el control de red y las sesiones del servidor siguen
        # gestionados por los módulos originales de la aplicación 3.1.6.
        try:
            comando = comando_apertura(raiz, modo)
            subprocess.Popen(comando, cwd=raiz)
        except (OSError, RuntimeError, ValueError) as error:
            messagebox.showerror("SEFEL", f"No se pudo abrir. {error}", parent=v)
            return
        v.destroy()

    for texto, ayuda, modo in (
        ("Abrir SEFEL — Servidor", "Este equipo administra y guarda los datos.", "servidor"),
        ("Abrir SEFEL — Cliente", "Conectarse a otro equipo servidor.", "cliente"),
        ("Respaldos del servidor", "Abrir la herramienta local de respaldo y restauración.", "respaldos"),
    ):
        fila = ttk.Frame(cuerpo)
        fila.pack(fill="x", pady=(12, 0))
        ttk.Button(fila, text=texto, command=lambda m=modo: abrir(m)).pack(anchor="w")
        ttk.Label(fila, text=ayuda, wraplength=490).pack(anchor="w", pady=(2, 0))
    ttk.Button(v, text="Cerrar", command=v.destroy).pack(anchor="e", padx=24, pady=14)
    v.mainloop()


def main(raiz=APP_ROOT, opciones=False):
    """Separa la instalación de la apertura de las opciones avanzadas."""
    preparacion = cargar_preparacion(raiz)
    preparacion.validar_paquete()
    if opciones:
        if not instalacion_lista(raiz):
            raise RuntimeError("Primero complete la instalación con Instalar.bat.")
        selector(raiz)
        return 0
    if instalacion_lista(raiz):
        # Reabrir el instalador no abre el programa ni repite la preparación.
        return preparacion.main(ya_instalado=True)
    (raiz / MARCA).unlink(missing_ok=True)
    return preparacion.main(al_completar=lambda: guardar_preparacion(raiz))


if __name__ == "__main__":
    try:
        sys.exit(main(opciones="--opciones" in sys.argv[1:]))
    except (OSError, RuntimeError, ValueError, ImportError) as error:
        v = tk.Tk()
        v.withdraw()
        messagebox.showerror("SEFEL", str(error), parent=v)
        v.destroy()
        sys.exit(1)
