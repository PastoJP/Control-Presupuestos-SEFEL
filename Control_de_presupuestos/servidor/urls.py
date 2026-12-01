from django.contrib import admin
from django.urls import path
from .views import estado_servidor


# Define las rutas disponibles dentro del servidor Django.
# Cada ruta permite acceder a una función específica del sistema.
urlpatterns = [

    # Ruta correspondiente al panel administrativo de Django.
    path("admin/", admin.site.urls),

    # Ruta que permite comprobar la disponibilidad del servidor.
    path("api/estado/", estado_servidor),

]