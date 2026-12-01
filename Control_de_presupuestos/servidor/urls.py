from django.urls import path
from .views import estado_servidor, api
urlpatterns = [path("api/estado/", estado_servidor), path("api/<str:operacion>/", api)]
