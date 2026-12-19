"""Sincronización de cada vista sin modificar Tkinter desde otros hilos."""
import logging
import queue
import threading
import tkinter as tk
from tkinter import messagebox

from . import cliente_api as api
from .configuracion import INTERVALO


def iniciar(vista, actualizar):
    """Configura la revisión periódica de conexión y cambios para la vista activa."""
    from .interfaz_profesional import configurar_vista, indicar, hay_modal, hijos_python
    ventana = vista.ventana
    configurar_vista(vista)
    # Cada vista dispone de una vida útil independiente del menú superior.
    ancla = getattr(vista, "contenedor", None)
    if ancla is None:
        ancla = hijos_python(ventana)[0]
    cola = queue.Queue()
    anterior = None
    activo = False
    reconectar = True
    detenido = False
    temporizador = None
    titulo = ventana.title().split(" | Sin conexión")[0].split(" | Actualización pendiente")[0].split(" | Conectado")[0]
    ventana.title(titulo)
    # Las respuestas de una cuenta anterior no pueden actualizar la nueva vista.
    token = api.TOKEN

    def consultar():
        """Consulta la revisión del servidor en otro hilo y entrega el resultado mediante una cola."""
        try:
            revision = api.solicitud(8002, "revision", {"actividad":api.actividad_pendiente()}, token=token)["resultado"]
            cola.put(("ok", revision))
        except api.ErrorAPI as error:
            cola.put(("sesion" if error.estado == 401 else "error", None))
        except Exception:
            cola.put(("error", None))

    def cancelar(event=None):
        """Cancela el temporizador de una vista que se destruye y evita que vuelva a actualizarse."""
        nonlocal detenido, temporizador
        if event is not None and event.widget != ancla:
            return
        detenido = True
        if temporizador is not None:
            try:
                ventana.after_cancel(temporizador)
            except tk.TclError:
                pass
            temporizador = None

    def ciclo():
        """Procesa las respuestas en el hilo gráfico, respeta formularios abiertos y reintenta consultas fallidas."""
        nonlocal anterior, activo, reconectar, temporizador
        temporizador = None
        if detenido or not ancla.winfo_exists() or api.TOKEN != token:
            return
        try:
            estado, revision = cola.get_nowait()
            activo = False
            if estado == "sesion":
                # No confundimos un token revocado con una caída de red.
                api.TOKEN = ""
                api.USUARIO = api.ROL = ""
                cancelar()
                for widget in hijos_python(ventana):
                    widget.destroy()
                from .login import LoginView
                LoginView(ventana)
                messagebox.showwarning("Sesión finalizada", "La sesión venció o fue cerrada. Inicie sesión nuevamente.", parent=ventana)
                return
            if estado == "ok":
                indicar(ventana, "Conectado")
                # Durante diálogos y edición se difiere la recarga para no
                # interferir con datos que el usuario todavía no ha guardado.
                modal = hay_modal(ventana)
                if not modal and not getattr(vista, "gasto_editando_id", None):
                    if reconectar or revision != anterior or getattr(vista, "_actualizacion_pendiente", False):
                        vista._actualizando_automaticamente = True
                        api.AUTOMATICA = True
                        try:
                            resultado = actualizar()
                        except api.ErrorAPI:
                            resultado = False
                        finally:
                            vista._actualizando_automaticamente = False
                            api.AUTOMATICA = False
                        # Primer ciclo y fallos parciales también se reintentan.
                        if resultado is False:
                            reconectar = True
                            ventana.title(titulo + " | Actualización pendiente")
                        else:
                            anterior, reconectar = revision, False
                            vista._actualizacion_pendiente = False
                            ventana.title(titulo)
                    else:
                        ventana.title(titulo)
            else:
                indicar(ventana, "Sin conexión")
                ventana.title(titulo + " | Sin conexión")
                reconectar = True
        except queue.Empty:
            pass
        except Exception as error:
            # La recarga automática nunca debe interrumpir un formulario ni
            # detener permanentemente la revisión de sesión y conexión.
            logging.getLogger("sefel.cliente").error(
                "Fallo de sincronización (%s)", type(error).__name__
            )
            reconectar = True
            if detenido or not ancla.winfo_exists():
                return
            ventana.title(titulo + " | Actualización pendiente")
        if not detenido:
            if not activo:
                activo = True
                threading.Thread(target=consultar, daemon=True).start()
            temporizador = ventana.after(INTERVALO, ciclo)

    ancla.bind("<Destroy>", cancelar, add="+")
    temporizador = ventana.after(0, ciclo)
