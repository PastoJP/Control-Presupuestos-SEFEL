# Cada proceso Django atiende únicamente las operaciones de su servicio.
import json
import os
import sqlite3
from sefel import cotizaciones, identificadores, proyecto_guiado
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from sefel import database as db
from . import seguridad
from .operaciones import CATALOGO, GESTION, LECTURA

# Informamos el estado y el nombre del servicio.
def estado_servidor(request):
    return JsonResponse({"estado":"activo", "servicio":os.environ.get("SEFEL_SERVICIO","auth")})

# Procesamos las operaciones HTTP según el servicio y los permisos.
@csrf_exempt
@require_POST
def api(request, operacion):
    servicio = os.environ.get("SEFEL_SERVICIO", "auth")
    # Controlamos las excepciones que puedan producirse durante la operación.
    try:
        if len(request.body)>65536:
            return JsonResponse({"error":"Solicitud demasiado grande"},status=413)
        datos = json.loads(request.body)
        # Comprobamos la condición requerida antes de continuar.
        if not isinstance(datos,dict): raise ValueError()
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        if servicio == "auth" and operacion == "login":
            usuario, clave = datos.get("usuario"), datos.get("clave")
            if not isinstance(usuario,str) or not isinstance(clave,str) or len(usuario)>128 or len(clave)>1024: raise ValueError()
            resultado, estado = seguridad.ingresar(usuario,clave,request.META.get("REMOTE_ADDR", "local"))
            return JsonResponse(resultado,status=estado)
        rol = seguridad.identidad(token)
        # Comprobamos el rol antes de continuar con la operación.
        if rol not in ("administrador","gerencia"):
            return JsonResponse({"error":"Sesión inválida o vencida"},status=401)
        if servicio == "auth" and operacion == "logout":
            seguridad.salir(token)
            return JsonResponse({"resultado":True})
        if servicio == "gestion" and operacion == "revision":
            import hashlib
            # Utilizamos la conexión a la base de datos dentro de un bloque de contexto.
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
        permitidas = {"catalogo":CATALOGO,"gestion":GESTION}.get(servicio,[])
        # Comprobamos la condición requerida antes de continuar.
        if operacion not in permitidas:
            return JsonResponse({"error":"Operación no disponible"},status=404)
        # Comprobamos el rol antes de continuar con la operación.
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
        resultado = funcion(
            *datos.get("args", []),
            **datos.get("kwargs", {})
        )

        return JsonResponse({"resultado":resultado},json_dumps_params={"allow_nan":False})
    except (ValueError,TypeError,KeyError):
        return JsonResponse({"error":"Datos inválidos"},status=400)
    except sqlite3.Error:
        return JsonResponse({"error":"No fue posible completar la operación de base de datos"},status=409)
