"""Procesos de escritorio con intérprete gráfico y salida a registros.

No invoca CMD, PowerShell ni usa opciones para ocultar consolas. Pythonw es
el intérprete gráfico de Windows que corresponde al entorno ya instalado.
"""
from pathlib import Path
import os
import subprocess
import sys
import traceback


def abrir_python(raiz, archivo, argumentos=(), env=None, registro="inicio_gui.log"):
    raiz = Path(raiz).resolve()
    interprete = (raiz / ".venv" / "Scripts" / "pythonw.exe"
                  if os.name == "nt" else Path(sys.executable))
    ruta = raiz / archivo
    for requerido in (interprete, ruta):
        if not requerido.is_file():
            raise RuntimeError(f"No se encuentra {requerido.name}. Revise la instalación.")
    entorno = dict(os.environ if env is None else env,
                  PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    # Se conservan las salidas de diagnóstico, incluso sin una consola.
    with (raiz / registro).open("ab") as salida:
        return subprocess.Popen([str(interprete), str(ruta), *argumentos],
                                cwd=raiz, env=entorno, stdin=subprocess.DEVNULL,
                                stdout=salida, stderr=subprocess.STDOUT)

def registrar_error(error):
    """Registra tipo y ubicación, sin copiar contraseñas ni datos ingresados."""
    lugares = " > ".join(f"{Path(f.filename).name}:{f.lineno}"
                         for f in traceback.extract_tb(error.__traceback__))
    if sys.stderr is not None:
        print(f"{type(error).__name__} en {lugares}", file=sys.stderr, flush=True)
