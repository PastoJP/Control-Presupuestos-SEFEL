"""Preparación gráfica de SEFEL con Python oficial y dependencias verificadas.

La preparación no cambia las políticas de seguridad.
Al finalizar solo se ofrece cerrar el asistente. La preparación y el arranque
son independientes y no se crean
accesos directos ni se modifica la configuración del antivirus.
"""
from pathlib import Path
import queue
import struct
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox

ROOT = Path(__file__).resolve().parent
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"
LOCK = "requirements-windows.lock"
VERSIONES = {(3, 12), (3, 13), (3, 14)}


def comando_dependencias(python):
    """Obtiene ruedas versionadas de PyPI y exige los hashes SHA-256 registrados."""
    return [
        str(python), "-m", "pip", "--isolated", "install",
        "--index-url", "https://pypi.org/simple",
        "--only-binary=:all:", "--require-hashes", "--no-cache-dir",
        "-r", str(ROOT / LOCK),
    ]


def validar_paquete():
    """Rechaza una copia mezclada con lanzadores retirados de la distribución."""
    if not (ROOT / LOCK).is_file() or not (ROOT / "lanzador.py").is_file():
        raise RuntimeError("Extraiga completamente el ZIP revisado antes de instalar.")
    # Solo se admiten el instalador BAT y las tres entradas EXE documentadas.
    # Los ejecutables y scripts de las versiones retiradas no
    # forman parte de esta entrega. Esta comprobación no es un antivirus.
    if any(p.suffix.casefold() in {".exe", ".bat", ".ps1", ".iss", ".cmd"}
           and p.name.casefold() not in {"instalar.bat", "sefel.exe", "servidor.exe", "abrir_sefel.exe"}
           for p in ROOT.iterdir() if p.is_file()):
        raise RuntimeError("Use una carpeta nueva con la distribución revisada, sin archivos de versiones retiradas.")


def instalar(progreso):
    """Instala y verifica dependencias sin tocar obras, cuentas o certificados."""
    if sys.version_info[:2] not in VERSIONES or struct.calcsize("P") != 8:
        raise RuntimeError("Se requiere Python oficial 3.12, 3.13 o 3.14 de 64 bits.")
    validar_paquete()
    with (ROOT / "instalacion.log").open("w", encoding="utf-8") as log:
        def ejecutar(cmd):
            # El proceso usa argumentos explícitos y el shell no interpreta comandos.
            # Se conserva un registro de las operaciones realizadas.
            log.write("Paso: " + " ".join(map(str, cmd)) + "\n")
            log.flush()
            subprocess.run(cmd, check=True, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)

        progreso(10, "Comprobando intérprete y entorno Python…")
        if not PYTHON.is_file():
            # El asistente gráfico se abre con pythonw.exe, pero venv se prepara
            # con el intérprete de consola correspondiente, conservando su salida.
            base = Path(sys.executable)
            if base.name.casefold() == "pythonw.exe":
                base = base.with_name("python.exe")
            ejecutar([str(base), "-m", "venv", str(ROOT / ".venv")])
        progreso(35, "Instalando ruedas verificadas desde PyPI oficial…")
        ejecutar(comando_dependencias(PYTHON))
        progreso(80, "Verificando compatibilidad de dependencias…")
        ejecutar([str(PYTHON), "-m", "pip", "check"])
        progreso(90, "Comprobando importaciones necesarias…")
        ejecutar([str(PYTHON), str(ROOT / "verificar_instalacion.py")])
    progreso(100, "Dependencias instaladas y verificadas.")


def main(al_completar=None, ya_instalado=False):
    """Conserva el diseño original y devuelve éxito solo tras verificar dependencias."""
    v = tk.Tk()
    v.title("Instalar SEFEL 3.1.6")
    v.geometry("650x420")
    v.minsize(580, 390)
    v.configure(bg="#F4F5F7")
    tk.Label(v, text="SEFEL | Instalación", bg="#C62828", fg="white",
             font=("Segoe UI", 20, "bold"), pady=16).pack(fill="x")
    pie = ttk.Frame(v, padding=(24, 0, 24, 16))
    pie.pack(fill="x", side="bottom")
    cuerpo = ttk.Frame(v, padding=24)
    cuerpo.pack(fill="both", expand=True)
    titulo = ttk.Label(cuerpo, text="Preparar este computador", font=("Segoe UI", 17, "bold"))
    titulo.pack(anchor="w")
    detalle = ttk.Label(cuerpo, wraplength=580, justify="left",
                        text="Se instalarán dependencias verificadas desde PyPI oficial en un entorno privado. No se modificarán las políticas de seguridad ni las bases de datos.")
    detalle.pack(anchor="w", pady=(10, 14))
    estado = tk.StringVar(value="Listo para instalar.")
    ttk.Label(cuerpo, textvariable=estado, wraplength=580).pack(anchor="w", pady=(8, 6))
    barra = ttk.Progressbar(cuerpo, maximum=100, mode="determinate")
    barra.pack(fill="x")
    porcentaje = tk.StringVar(value="0 %")
    ttk.Label(cuerpo, textvariable=porcentaje).pack(anchor="e", pady=(3, 0))
    instruccion = ttk.Label(cuerpo, text="", wraplength=580, justify="left")
    instruccion.pack(anchor="w", pady=12)
    cola = queue.Queue()
    trabajando = False
    completada = False

    def cerrar():
        if trabajando:
            messagebox.showinfo("Instalación en curso", "Espere a que termine el proceso.", parent=v)
        else:
            v.destroy()

    def mostrar_exito():
        """La instalación verificada termina con una única acción: cerrar."""
        nonlocal completada
        completada = True
        titulo.configure(text="SEFEL instalado correctamente")
        detalle.configure(text="La instalación terminó correctamente. Puede cerrar esta ventana.")
        estado.set("Instalación completada y verificada.")
        barra["value"] = 100
        porcentaje.set("100 %")
        instruccion.configure(text="Para iniciar SEFEL, cierre esta ventana y abra SEFEL.exe.")
        cerrar_secundario.pack_forget()
        boton.configure(text="Cerrar", command=cerrar, state="normal")

    def comenzar():
        nonlocal trabajando
        if trabajando:
            return
        trabajando = True
        boton.configure(state="disabled")
        barra["value"] = 0
        porcentaje.set("0 %")
        instruccion.configure(text="")

        def trabajo():
            try:
                instalar(lambda n, m: cola.put(("progreso", min(n, 95), m)))
                # Publicar la marca antes de mostrar éxito, incluso si se cierra con X.
                if al_completar is not None:
                    al_completar()
                cola.put(("ok", 100, "Instalación completada y verificada."))
            except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
                mensaje = str(error) if isinstance(error, RuntimeError) else "Revise instalacion.log y el registro de su antivirus. No desactive ninguna protección."
                cola.put(("error", 0, mensaje))

        def revisar():
            nonlocal trabajando, completada
            try:
                tipo, n, m = cola.get_nowait()
            except queue.Empty:
                v.after(150, revisar)
                return
            barra["value"] = n
            porcentaje.set(f"{n} %")
            estado.set(m)
            if tipo == "progreso":
                v.after(150, revisar)
                return
            trabajando = False
            if tipo == "ok":
                mostrar_exito()
            else:
                boton.configure(text="Reintentar", state="normal")

        threading.Thread(target=trabajo, daemon=True).start()
        v.after(150, revisar)

    v.protocol("WM_DELETE_WINDOW", cerrar)
    cerrar_secundario = ttk.Button(pie, text="Cerrar", command=cerrar)
    cerrar_secundario.pack(side="left")
    boton = ttk.Button(pie, text="Instalar", command=comenzar)
    boton.pack(side="right")
    if ya_instalado:
        mostrar_exito()
    v.mainloop()
    return 0 if completada else 1


if __name__ == "__main__":
    sys.exit(main())
