"""API de cada servicio: autorización, validación y errores controlados."""
import json
import logging
import os
import sqlite3

from django.core.exceptions import RequestDataTooBig
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET

from sefel import cotizaciones, identificadores, proyecto_guiado
from sefel import database as db
from sefel.validaciones import argumentos, ErrorValidacion
from . import seguridad, mantenimiento
from .operaciones import CATALOGO, GESTION, LECTURA

logger = logging.getLogger(__name__)
LIMITE_SOLICITUD = 65536


def error(mensaje, estado):
    """Construye una respuesta JSON uniforme con el mensaje y estado HTTP correspondiente."""
    return JsonResponse({"error": mensaje}, status=estado)


@require_GET
def estado_servidor(request):
    """Identifica el servicio que está activo para la comprobación de conectividad."""
    return JsonResponse({"estado": "activo", "servicio": os.environ.get("SEFEL_SERVICIO", "auth")})


def _objeto_sin_duplicados(pares):
    """Evita que claves repetidas oculten un dato enviado en la solicitud."""
    resultado={}
    for clave,valor in pares:
        if clave in resultado:
            raise ValueError("Campo JSON duplicado.")
        resultado[clave]=valor
    return resultado


def _rechazar_constante(valor):
    """Rechaza constantes no finitas de JSON para proteger los cálculos."""
    raise ValueError("Número JSON no válido.")


@csrf_exempt  # La API no autentica con cookies: exige un token Bearer explícito.
@require_POST
def api(request, operacion):
    """Controla la entrada HTTP: interpreta JSON, valida sesión y rol, despacha operaciones y responde con errores controlados."""
    servicio = os.environ.get("SEFEL_SERVICIO", "auth")
    try:
        if len(request.body) > LIMITE_SOLICITUD:
            return error("Solicitud demasiado grande.", 413)
        datos = json.loads(request.body, parse_constant=_rechazar_constante, object_pairs_hook=_objeto_sin_duplicados)
        if not isinstance(datos, dict):
            return error("Datos inválidos.", 400)
        origen = request.META.get("REMOTE_ADDR", "local")
        if os.environ.get("SEFEL_TLS")=="1" and not request.is_secure():
            return error("La conexión requiere HTTPS.", 403)
        if servicio == "auth" and operacion == "login":
            usuario, clave = datos.get("usuario"), datos.get("clave")
            if (not isinstance(usuario, str) or not isinstance(clave, str)
                    or len(usuario) > 128 or len(clave) > 1024
                    or any(0xD800 <= ord(c) <= 0xDFFF for c in usuario + clave)):
                return error("Usuario o contraseña incorrectos.", 400)
            resultado, estado = seguridad.ingresar(usuario, clave, origen)
            return JsonResponse(resultado, status=estado)
        if servicio == "auth" and operacion == "completar_acceso":
            resultado,estado=seguridad.completar_acceso(datos.get("ticket"),datos,origen)
            return JsonResponse(resultado,status=estado)
        if servicio == "auth" and operacion == "cancelar_acceso":
            seguridad.cancelar_acceso(datos.get("ticket"),origen)
            return JsonResponse({"resultado":True})

        cabecera = request.headers.get("Authorization", "")
        token = cabecera[7:] if cabecera.startswith("Bearer ") else ""
        # La revisión automática no cuenta como interacción humana.
        actividad = (datos.get("actividad") is True if operacion=="revision"
                     else datos.get("_automatica") is not True)
        identidad=seguridad.identidad_actual(token,actividad)
        if not identidad:
            return error("Sesión inválida, vencida o cerrada por inactividad.",401)
        actor,rol=identidad

        if servicio == "auth":
            if operacion=="logout":
                seguridad.salir(token)
                return JsonResponse({"resultado":True})
            if operacion=="cambiar_mi_clave":
                resultado=seguridad.cambiar_mi_clave(actor,datos.get("anterior"),datos.get("nueva"))
                return JsonResponse({"resultado":resultado})
            # Lista cerrada: no se resuelve libremente una función de seguridad.
            acciones={
                "listar_usuarios":lambda:seguridad.listar_usuarios(actor),
                "crear_cuenta":lambda:seguridad.crear_cuenta(actor,datos.get("usuario"),datos.get("clave"),datos.get("rol")),
                "cambiar_estado_cuenta":lambda:seguridad.cambiar_estado_cuenta(actor,datos.get("usuario"),datos.get("activo")),
                "asignar_clave_temporal":lambda:seguridad.asignar_clave_temporal(actor,datos.get("usuario"),datos.get("clave")),
                "listar_eventos":lambda:seguridad.listar_eventos(actor),
                "estado_respaldos":lambda:mantenimiento.consultar_estado(actor),
                "configurar_respaldos":lambda:mantenimiento.configurar(actor,datos.get("habilitado"),datos.get("intervalo")),
                "crear_respaldo":lambda:mantenimiento.ejecutar(actor),
            }
            if operacion not in acciones:
                return error("Operación no disponible.",404)
            if rol!="administrador":
                return error("Permiso denegado.",403)
            return JsonResponse({"resultado":acciones[operacion]()},json_dumps_params={"allow_nan":False})

        if servicio == "gestion" and operacion == "revision":
            return JsonResponse({"resultado": mantenimiento.revision()})

        permitidas = {"catalogo": CATALOGO, "gestion": GESTION}.get(servicio, ())
        if operacion not in permitidas:
            return error("Operación no disponible.", 404)
        if rol != "administrador" and operacion not in LECTURA:
            return error("Permiso denegado.", 403)
        funcion = (getattr(proyecto_guiado, operacion, None)
                   or getattr(identificadores, operacion, None)
                   or getattr(cotizaciones, operacion, None)
                   or getattr(db, operacion))
        args, kwargs = argumentos(funcion, datos.get("args", []), datos.get("kwargs", {}))
        try:
            resultado = funcion(*args, **kwargs)
        except ErrorValidacion:
            raise
        except ValueError as exc:
            # Los ValueError de las operaciones de negocio indican reglas
            # incumplidas (por ejemplo, cotización sin partidas o APU inactivo).
            return error(str(exc) if type(exc) is ValueError else "Datos inválidos.", 400)
        # El registro muestra quién realizó una operación y cuándo, sin almacenar
        # datos de clientes ni credenciales. Una falla de auditoría posterior al
        # commit no se presenta como un fallo de guardado (evita duplicados).
        if operacion not in LECTURA and resultado is not False:
            try:
                seguridad.evento(actor, "Operación: "+operacion, origen)
            except (sqlite3.Error, OSError):
                logger.warning("No se pudo registrar la operación ya completada.")
        return JsonResponse({"resultado": resultado}, json_dumps_params={"allow_nan": False})
    except RequestDataTooBig:
        return error("Solicitud demasiado grande.", 413)
    except ErrorValidacion as exc:
        return error(str(exc), 400)
    except (ValueError, TypeError, KeyError, OverflowError):
        return error("Datos inválidos.", 400)
    except sqlite3.IntegrityError:
        return error("Los datos incumplen una restricción de la base de datos.", 409)
    except sqlite3.OperationalError:
        logger.warning("Error operativo de SQLite en operación autorizada.")
        return error("La base de datos no está disponible temporalmente. Compruebe el registro antes de reintentar.", 503)
    except (sqlite3.Error, OSError):
        logger.error("No fue posible acceder a los datos de SEFEL.")
        return error("No fue posible completar la operación de base de datos.", 503)
    except Exception:
        # No se envían trazas, rutas internas ni datos de la solicitud al cliente.
        logger.error("Error inesperado en la API de SEFEL.")
        return error("Error interno. Si persiste, contacte con el administrador.", 500)
