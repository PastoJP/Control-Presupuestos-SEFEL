"""Comprobación local de las importaciones; no inicia servicios ni modifica datos."""
def comprobar():
    # Las bibliotecas se importan de forma explícita desde el entorno instalado.
    # Un error de importación debe producir una salida distinta de cero.
    import tkinter
    import django
    import rest_framework
    import reportlab
    import openpyxl
    import cryptography
    import cheroot
    import sefel.login
    import sefel.reportes_excel
    # Comprueba también los archivos que el servidor necesita leer, sin
    # iniciar Django, crear claves ni modificar la base de datos.
    from comprobacion_archivos import comprobar_archivos_servidor
    from pathlib import Path
    comprobar_archivos_servidor(Path(__file__).resolve().parent)
    import servidor.secretos
    # Los accesos gráficos convencionales requieren el intérprete GUI del entorno.
    import os
    import sys
    if os.name == "nt" and not Path(sys.executable).with_name("pythonw.exe").is_file():
        raise RuntimeError("El entorno Python no contiene su intérprete gráfico.")
    print("Importaciones de SEFEL verificadas.")


if __name__ == "__main__":
    comprobar()
