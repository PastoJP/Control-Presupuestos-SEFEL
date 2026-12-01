from django.http import JsonResponse


# Esta función permite comprobar si el servidor está funcionando.
# Recibe una solicitud HTTP y devuelve una respuesta en formato JSON.
# Se utilizará posteriormente para verificar la conexión
# entre la aplicación de escritorio y el servidor.
def estado_servidor(request):
    return JsonResponse({
        "estado": "activo",
        "mensaje": "Servidor SEFEL funcionando correctamente"
    })