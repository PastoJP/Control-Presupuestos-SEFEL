"""Conexión gráfica y ciclo de vida de los servicios propios de la sesión."""
import ipaddress
import json
import os
from pathlib import Path
import queue
import socket
import subprocess
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from comprobacion_archivos import comprobar_archivos_servidor
from conexion_inicio import verificar_ronda, esperar_conexion, SERVICIOS
from lanzador import CONFIG, direccion_local
from procesos_gui import abrir_python, registrar_error


class ClienteSinConexion(RuntimeError):
    """El cliente no pudo comprobar la identidad y disponibilidad del servidor."""


def detalle_conexion_cliente(host):
    """Da pasos concretos sin asumir que una comprobación fallida es un fallo de red."""
    if ipaddress.IPv4Address(host).is_loopback:
        return ("No se pudo verificar el servidor de este computador.\n\n"
                "Abra SEFEL Servidor y manténgalo abierto. Después, abra otro menú "
                "SEFEL.exe y elija SEFEL Cliente. Si ya está abierto, compruebe que "
                "corresponda a esta instalación y al certificado público seleccionado.")
    return ("No se pudo verificar el servidor indicado.\n\n"
            "Compruebe que SEFEL Servidor esté abierto en el otro computador, "
            "que permita conexiones de red y que la dirección IPv4 y el certificado "
            "público correspondan a ese servidor. Vuelva a intentar cuando esté disponible.")


def construir_entorno(raiz, modo, host="127.0.0.1", certificado=None, red=False):
    """Prepara HTTPS con la identidad original, sin cambiar los datos ni permisos."""
    servidor = modo in ("servidor", "red")
    ip = str(ipaddress.IPv4Address(host.strip()))
    if ip == "0.0.0.0" or ipaddress.ip_address(ip).is_multicast:
        raise ValueError("Introduzca una dirección IPv4 válida.")
    if servidor and not red:
        ip = "127.0.0.1"
    certificado = raiz / "certificado_SEFEL.pem" if servidor else Path(certificado)
    if not servidor and not certificado.is_file():
        if ipaddress.IPv4Address(ip).is_loopback:
            raise ValueError("Falta el certificado público seleccionado. Inicie SEFEL Servidor "
                             "en este computador o seleccione su certificado_SEFEL.pem.")
        raise ValueError("Seleccione el certificado público entregado por el administrador.")
    env = dict(os.environ, SEFEL_DB_PATH=str(raiz / "servidor.db"),
               SEFEL_PRIVADO=str(raiz / ".sefel-private"), SEFEL_TLS="1",
               SEFEL_HOST="127.0.0.1" if servidor else ip,
               SEFEL_HOSTS="localhost,127.0.0.1," + ip,
               SEFEL_CERTIFICADO=str(certificado),
               SEFEL_BIND="0.0.0.0" if servidor and red else "127.0.0.1")
    env.pop("SEFEL_STOP_FILE", None)
    return env


def puertos_en_uso():
    """Solo consulta puertos, nunca detiene procesos externos."""
    ocupados = []
    for puerto, _ in SERVICIOS:
        try:
            with socket.create_connection(("127.0.0.1", puerto), timeout=0.25):
                ocupados.append(puerto)
        except OSError:
            pass
    return ocupados


class ServidorPropio:
    """Solicita al supervisor su cierre normal mediante un marcador exclusivo."""
    def __init__(self, raiz, env):
        comprobar_archivos_servidor(raiz)
        self.temporal = tempfile.TemporaryDirectory(prefix="sefel-sesion-")
        self.senal = Path(self.temporal.name) / "detener"
        try:
            self.proceso = abrir_python(
                raiz, "iniciar_servidor.py",
                env=dict(env, SEFEL_STOP_FILE=str(self.senal)),
                registro="servidor_consola.log")
        except BaseException:
            self.temporal.cleanup()
            raise

    def detener(self, informar):
        """No mata procesos ajenos ni abandona un supervisor aún activo."""
        if self.proceso.poll() is None:
            # Si hay un fallo temporal de escritura, permanecer a la espera,
            # informando al usuario en lugar de abandonar los servicios.
            while self.proceso.poll() is None:
                try:
                    self.senal.touch()
                    break
                except OSError:
                    informar("No se pudo solicitar el cierre. Revise el registro; se volverá a intentar.")
                    try:
                        self.proceso.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        pass
            while self.proceso.poll() is None:
                try:
                    self.proceso.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    informar("Esperando que finalicen los servicios y las tareas de respaldo…")
        codigo = self.proceso.returncode
        self.temporal.cleanup()
        if codigo:
            raise RuntimeError("El servidor terminó con un error. Consulte servidor_inicio.log y servidor_consola.log.")


def ejecutar_sesion(raiz, modo, env, informar, app_abierta, mostrar):
    """Verifica todos los servicios, abre el cliente, y recoge solo su servidor."""
    propio = None
    host, cert = env["SEFEL_HOST"], env["SEFEL_CERTIFICADO"]
    try:
        informar("Comprobando los tres servicios HTTPS…")
        listo = verificar_ronda(host, cert)
        if modo in ("servidor", "red") and not listo:
            ocupados = puertos_en_uso()
            if ocupados:
                detalle = ("Los puertos " + ", ".join(map(str, ocupados)) +
                           " están ocupados y no se verificó el servidor de esta instalación. "
                           "Cierre el servidor anterior antes de continuar. Si no encuentra su ventana, "
                           "guarde su trabajo y reinicie Windows.")
                if not (raiz / "servidor.db").is_file():
                    detalle += "\n\nEsta instalación todavía no tiene una base central."
                raise RuntimeError(detalle)
            informar("Preparando la base central y el servidor…")
            propio = ServidorPropio(raiz, env)
        elif listo and modo == "red" and env["SEFEL_BIND"] == "0.0.0.0":
            raise RuntimeError("Ya existe un servidor local activo. Ciérrelo antes de cambiar su configuración de red.")
        if not listo and not esperar_conexion(host, cert,
                                               proceso=propio.proceso if propio else None,
                                               plazo=45 if propio else 15):
            if modo == "cliente":
                raise ClienteSinConexion(detalle_conexion_cliente(host))
            raise RuntimeError("No se verificaron los tres servicios. Revise servidor_inicio.log, IP, certificado y conexión.")
        if modo == "cliente" and env.get("SEFEL_INICIO_AUTOMATICO") != "1":
            try:
                CONFIG.parent.mkdir(parents=True, exist_ok=True)
                CONFIG.write_text(json.dumps({"host": host, "cert": cert}), encoding="utf-8")
            except OSError:
                pass
        informar("Conexión verificada. Abriendo SEFEL…")
        app = abrir_python(raiz, "app.py", env=env, registro="cliente_inicio.log")
        app_abierta()
        resultado = app.wait()
        if env.get("SEFEL_INICIO_AUTOMATICO") == "1":
            from configuracion_inicio import ABRIR_CONFIGURACION, ABRIR_RECUPERACION
            if resultado in (ABRIR_CONFIGURACION, ABRIR_RECUPERACION):
                return resultado
        if resultado:
            raise RuntimeError("SEFEL se cerró con un error. Consulte cliente_inicio.log.")
        return 0
    finally:
        if propio is not None:
            mostrar()
            informar("Cerrando los servicios de SEFEL. Espere un momento…")
            propio.detener(informar)


def main(raiz, modo):
    ventana = tk.Tk()
    ventana.title("SEFEL | Servidor" if modo != "cliente" else "SEFEL | Cliente")
    ventana.geometry("680x550" if modo == "cliente" else "680x480")
    ventana.minsize(620, 510 if modo == "cliente" else 460)
    ventana.configure(bg="#F4F5F7")
    tk.Label(ventana, text="SEFEL | " + ("Cliente" if modo == "cliente" else "Servidor"),
             bg="#C62828", fg="white", font=("Segoe UI", 22, "bold"), pady=18).pack(fill="x")
    cuerpo = ttk.Frame(ventana, padding=22)
    cuerpo.pack(fill="both", expand=True)
    tk.Label(cuerpo, text="Conexión segura", font=("Segoe UI", 15, "bold")).pack(pady=(0, 12))
    formulario = ttk.Frame(cuerpo)
    config = {}
    try:
        datos = json.loads(CONFIG.read_text(encoding="utf-8"))
        if isinstance(datos, dict):
            config = {k: v for k, v in datos.items() if isinstance(v, str)}
    except (OSError, ValueError):
        pass
    host = tk.StringVar(value=direccion_local() if modo == "red" else config.get("host", "127.0.0.1"))
    cert = tk.StringVar(value=config.get("cert", str(raiz / "certificado_SEFEL.pem")))
    red = tk.BooleanVar(value=False)
    ttk.Label(formulario, text="Dirección IPv4 del servidor").pack()
    ttk.Entry(formulario, textvariable=host, width=35).pack(pady=5)
    if modo == "red":
        ttk.Checkbutton(formulario, text="Permitir conexión desde otros computadores de la red",
                        variable=red).pack(pady=5)
        ttk.Label(formulario, text="Las cuentas de demostración solo se admiten en el PC servidor.").pack()
        ttk.Label(formulario, text="Al cerrar SEFEL Servidor se desconectarán los clientes de este servidor.",
                  wraplength=560, justify="center").pack(pady=4)
    else:
        if modo == "cliente":
            ttk.Label(formulario, text="SEFEL Cliente requiere un servidor activo. "
                      "Para usarlo en este equipo, mantenga abierto SEFEL Servidor.", 
                      wraplength=550, justify="center").pack(pady=(4, 8))
        fila = ttk.Frame(formulario)
        fila.pack(pady=8)
        ttk.Entry(fila, textvariable=cert, width=40).pack(side="left")
        def elegir():
            ruta = filedialog.askopenfilename(parent=ventana, title="Certificado público del servidor",
                                              filetypes=[("Certificado PEM", "*.pem")])
            if ruta:
                cert.set(ruta)
        ttk.Button(fila, text="Certificado…", command=elegir).pack(side="left", padx=5)

    mensaje = tk.StringVar(value="Preparando conexión…")
    ttk.Label(cuerpo, textvariable=mensaje, wraplength=550, justify="center").pack(pady=12)
    progreso = ttk.Progressbar(cuerpo, mode="indeterminate", length=360)
    progreso.pack(pady=6)
    cola = queue.Queue()
    ocupado = False

    def cerrar():
        if ocupado:
            messagebox.showinfo("SEFEL", "Espere a que termine el proceso de conexión o cierre.", parent=ventana)
        else:
            ventana.destroy()

    def iniciar(env):
        nonlocal ocupado
        if ocupado:
            return
        ocupado = True
        formulario.pack_forget()
        boton.configure(state="disabled")
        progreso.start(12)
        def trabajo():
            try:
                ejecutar_sesion(raiz, modo, env,
                    lambda m: cola.put(("estado", m)),
                    lambda: cola.put(("app", None)),
                    lambda: cola.put(("mostrar", None)))
            except ClienteSinConexion as error:
                registrar_error(error)
                cola.put(("reintentar", str(error)))
            except Exception as error:
                registrar_error(error)
                # No se muestran trazas ni datos sensibles en el cuadro de aviso.
                detalle = str(error) if isinstance(error, (RuntimeError, OSError, ValueError)) else (
                    f"No se pudo completar la operación ({type(error).__name__}). Consulte los registros de inicio.")
                cola.put(("error", detalle))
            else:
                cola.put(("fin", None))
        threading.Thread(target=trabajo, daemon=True).start()

    def conectar():
        try:
            env = construir_entorno(raiz, modo, host.get(), cert.get(), red.get())
        except (OSError, ValueError) as error:
            messagebox.showwarning("SEFEL", str(error), parent=ventana)
            return
        iniciar(env)

    def configurar():
        formulario.pack(before=boton, pady=8, fill="x")
        mensaje.set("Introduzca los datos de conexión HTTPS." if modo != "cliente" else
                    "No se verificó automáticamente un servidor local. Seleccione la dirección y el certificado.")
        boton.configure(state="normal")

    def revisar():
        nonlocal ocupado
        try:
            while True:
                tipo, valor = cola.get_nowait()
                if tipo == "estado":
                    mensaje.set(valor)
                elif tipo == "app":
                    ventana.withdraw()
                elif tipo == "mostrar":
                    ventana.deiconify()
                elif tipo == "configurar":
                    ocupado = False
                    progreso.stop()
                    configurar()
                elif tipo == "reintentar":
                    ocupado = False
                    progreso.stop()
                    ventana.deiconify()
                    configurar()
                    mensaje.set("Conexión no verificada. Revise los datos y vuelva a conectar.")
                    messagebox.showwarning("SEFEL | Conexión no disponible", valor, parent=ventana)
                elif tipo in ("fin", "error"):
                    ocupado = False
                    progreso.stop()
                    ventana.deiconify()
                    if tipo == "error":
                        messagebox.showerror("SEFEL", valor, parent=ventana)
                    ventana.destroy()
                    return
                elif tipo == "local":
                    ocupado = False
                    iniciar(valor)
        except queue.Empty:
            ventana.after(150, revisar)

    boton = ttk.Button(cuerpo, text="Conectar" if modo == "cliente" else "Iniciar SEFEL", command=conectar)
    boton.pack(pady=5)
    ttk.Button(cuerpo, text="Volver al inicio", command=cerrar).pack(pady=5)
    ventana.protocol("WM_DELETE_WINDOW", cerrar)
    if modo == "servidor":
        boton.configure(state="disabled")
        ventana.after(80, lambda: iniciar(construir_entorno(raiz, modo)))
    elif modo == "red":
        configurar()
    else:
        ocupado = True
        boton.configure(state="disabled")
        progreso.start(12)
        def comprobar_local():
            try:
                certificado = raiz / "certificado_SEFEL.pem"
                if verificar_ronda("127.0.0.1", certificado):
                    cola.put(("local", construir_entorno(raiz, modo, certificado=certificado)))
                    return
            except (OSError, ValueError):
                pass
            cola.put(("configurar", None))
        threading.Thread(target=comprobar_local, daemon=True).start()
    ventana.after(150, revisar)
    ventana.mainloop()
