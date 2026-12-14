# Cada proceso Django atiende únicamente las operaciones de su servicio.
import json
import os
import sqlite3
from sefel import cotizaciones, identificadores, proyecto_guiado
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from sefel import database as db
from sefel.validaciones import argumentos, ErrorValidacion
from . import seguridad
from .operaciones import CATALOGO, GESTION, LECTURA

# Devuelve el estado del servicio para las comprobaciones de disponibilidad.
def estado_servidor(request):
    return JsonResponse({"estado":"activo", "servicio":os.environ.get("SEFEL_SERVICIO","auth")})

# Punto de entrada HTTP: comprueba servicio, sesión, permisos y argumentos antes de ejecutar una operación permitida; convierte errores en respuestas JSON.
@csrf_exempt
@require_POST
def api(request, operacion):
    servicio = os.environ.get("SEFEL_SERVICIO", "auth")
    try:
        if len(request.body)>65536:
            return JsonResponse({"error":"Solicitud demasiado grande"},status=413)
        # Interpretar el cuerpo JSON; se espera un objeto con los datos de la operación.
        datos = json.loads(request.body)
        if not isinstance(datos,dict): raise ValueError()
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        if servicio == "auth" and operacion == "login":
            usuario, clave = datos.get("usuario"), datos.get("clave")
            if not isinstance(usuario,str) or not isinstance(clave,str) or len(usuario)>128 or len(clave)>1024: raise ValueError()
            resultado, estado = seguridad.ingresar(usuario,clave,request.META.get("REMOTE_ADDR", "local"))
            return JsonResponse(resultado,status=estado)
        # Consultar el rol desde la sesión del servidor, no desde un valor declarado por el cliente.
        rol = seguridad.identidad(token)
        if rol not in ("administrador","gerencia"):
            return JsonResponse({"error":"Sesión inválida o vencida"},status=401)
        if servicio == "auth" and operacion == "logout":
            seguridad.salir(token)
            return JsonResponse({"resultado":True})
        if servicio == "gestion" and operacion == "revision":
            import hashlib
            with db.obtener_conexion() as c:
                # Tablas que se supervisan para detectar cambios
                # y sincronizar la información entre los clientes.
                tablas = (
                    "obras",
                    "recursos",
                    "partidas",
                    "apu_detalle",
                    "presupuestos",
                    "gastos",
                    "cotizaciones",
                    "cotizacion_detalle"
                )

                datos = [
                    c.execute(
                        "SELECT * FROM " + tabla + " ORDER BY id"
                    ).fetchall()
                    for tabla in tablas
                ]

            return JsonResponse({"resultado":hashlib.sha256(repr(datos).encode()).hexdigest()})
        # Limitar las operaciones a la lista explícita del servicio antes de buscar funciones.
        permitidas = {"catalogo":CATALOGO,"gestion":GESTION}.get(servicio,[])
        if operacion not in permitidas:
            return JsonResponse({"error":"Operación no disponible"},status=404)
        if rol != "administrador" and operacion not in LECTURA:
            return JsonResponse({"error":"Permiso denegado"},status=403)
                # Buscamos la operación solicitada en el módulo de cotizaciones.
        funcion = getattr(proyecto_guiado, operacion, None) or getattr(identificadores, operacion, None) or getattr(cotizaciones, operacion, None)

        # Si la operación no pertenece a cotizaciones,
        # utilizamos las funciones originales de database.py.
        if funcion is None:
            funcion = getattr(db, operacion)

        # Ejecutamos la función utilizando los argumentos
        # recibidos desde la aplicación cliente.
        # Validar firma, tipos y rangos antes de llamar a la operación autorizada.
        args, kwargs = argumentos(funcion, datos.get("args", []), datos.get("kwargs", {}))
        resultado = funcion(*args, **kwargs)

        return JsonResponse({"resultado":resultado},json_dumps_params={"allow_nan":False})
    except ErrorValidacion as error:
        return JsonResponse({"error":str(error)},status=400)
    except (ValueError,TypeError,KeyError,OverflowError):
        return JsonResponse({"error":"Datos inválidos"},status=400)
    except sqlite3.Error:
        return JsonResponse({"error":"No fue posible completar la operación de base de datos"},status=409)
