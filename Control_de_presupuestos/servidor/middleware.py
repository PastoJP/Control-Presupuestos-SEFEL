"""Respuestas API no almacenables por cachés intermedias."""
class NoGuardarAPI:
    def __init__(self,get_response):
        self.get_response=get_response
    def __call__(self,request):
        respuesta=self.get_response(request)
        respuesta["Cache-Control"]="no-store"
        respuesta["Pragma"]="no-cache"
        return respuesta
