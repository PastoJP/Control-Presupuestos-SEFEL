# Un único temporizador por vista. Se cancela al destruir su widget de referencia.
import threading
import queue
from . import cliente_api as api
from .configuracion import INTERVALO

# Configuramos la sincronización periódica de la vista.
def iniciar(vista, actualizar):
    ventana=vista.ventana
    ancla=ventana.winfo_children()[0]
    cola=queue.Queue()
    anterior=None
    activo=False
    titulo=ventana.title().split(" | Sin conexión")[0]
    # Consultamos la revisión de datos en el servidor.
    # Encapsula la operación de consultar dentro de sincronizacion para separar esta responsabilidad del resto del flujo.
    def consultar():
        # Controlamos las excepciones que puedan producirse durante la operación.
        try:
            datos=api.solicitud(8002,"revision",{})["resultado"]
            cola.put((True,datos))
        except Exception:
            cola.put((False,None))
    # Procesamos la respuesta y programamos la siguiente comprobación.
    def ciclo():
        nonlocal anterior,activo
        # Comprobamos la condición requerida antes de continuar.
        if not ancla.winfo_exists(): return
        # Controlamos las excepciones que puedan producirse durante la operación.
        try:
            ok,revision=cola.get_nowait()
            activo=False
            ventana.title(titulo if ok else titulo+" | Sin conexión")
            if ok and revision != anterior:
                # No interrumpir formularios modales ni ediciones de gastos.
                if not any(w.winfo_class()=="Toplevel" for w in ventana.winfo_children()) and not getattr(vista,"gasto_editando_id",None):
                    # Comprobamos la condición requerida antes de continuar.
                    if anterior is not None:
                        # Controlamos las excepciones que puedan producirse durante la operación.
                        try: actualizar()
                        except api.ErrorAPI: pass
                    anterior=revision
        except queue.Empty: pass
        # Comprobamos la condición requerida antes de continuar.
        if not activo:
            activo=True
            threading.Thread(target=consultar,daemon=True).start()
        ventana.after(INTERVALO,ciclo)
    ventana.after(INTERVALO,ciclo)
