# Inicia tres procesos independientes. Solo el equipo servidor necesita SQLite.
import os, sys, shutil, subprocess
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
if not Path("servidor.db").exists():
    if not Path("sefel.db").exists(): sys.exit("Falta la base original sefel.db")
    shutil.copy2("sefel.db", "servidor.db")
os.environ["DJANGO_SETTINGS_MODULE"] = "servidor.settings"
import django
django.setup()
# Importamos la función que prepara las tablas de cotizaciones.
from sefel.cotizaciones import crear_tablas_cotizaciones

# Creamos las tablas en la base de datos centralizada.
# Si ya existen, se conservan sus registros.
crear_tablas_cotizaciones()
from servidor.seguridad import preparar
preparar()
procesos=[]
try:
    for servicio, puerto in [("auth",8000),("catalogo",8001),("gestion",8002)]:
        env=dict(os.environ,SEFEL_SERVICIO=servicio)
        procesos.append(subprocess.Popen([sys.executable,"manage.py","runserver",f"0.0.0.0:{puerto}","--noreload"],env=env))
    print("Servicios iniciados. Ctrl+C para detenerlos.",flush=True)
    while all(p.poll() is None for p in procesos):
        import time
        time.sleep(1)
finally:
    for p in procesos:
        if p.poll() is None: p.terminate()
    for p in procesos: p.wait()
