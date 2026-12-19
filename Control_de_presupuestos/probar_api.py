"""Pruebas HTTP de Django con la base temporal del conjunto de regresión.

Se ejecutan cuando las dependencias de requirements.txt están instaladas.
No arranca puertos ni modifica la base del cliente.
"""
import importlib.util
import json
import os
import unittest
from unittest.mock import patch

from probar_estabilidad import BaseTemporal

DISPONIBLE = importlib.util.find_spec("django") is not None
if DISPONIBLE:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "servidor.settings")
    import django
    with patch.dict(os.environ, {"SEFEL_SECRET_KEY": "clave-exclusiva-de-pruebas-no-utilizar-en-produccion"}):
        django.setup()
    from django.test import Client, override_settings


@unittest.skipUnless(DISPONIBLE, "Django no instalado en este entorno")
class API(BaseTemporal):
    def setUp(self):
        super().setUp()
        config = override_settings(ALLOWED_HOSTS=["testserver"])
        config.enable()
        self.addCleanup(config.disable)
        self.http = Client()
        from sefel import database as db
        with db.obtener_conexion() as c: c.execute("UPDATE usuarios SET rol='administrador' WHERE usuario='prueba'")

    def post(self, servicio, operacion, datos, token="", prefijo="Bearer "):
        with patch.dict(os.environ, {"SEFEL_SERVICIO": servicio}):
            return self.http.post(f"/api/{operacion}/", json.dumps(datos),
                                  content_type="application/json", HTTP_AUTHORIZATION=prefijo+token)

    def iniciar(self, usuario="prueba", clave="Clave temporal segura"):
        r = self.post("auth", "login", {"usuario": usuario, "clave": clave})
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()["token"]

    def test_contador_visible_en_respuesta_http(self):
        for n in (1, 2, 3):
            respuesta = self.post("auth", "login", {"usuario": "prueba", "clave": "mal"})
            self.assertEqual(respuesta.status_code, 429 if n == 3 else 401)
            self.assertEqual(respuesta.json()["intentos"], n)
            self.assertEqual(respuesta.json()["intentos_restantes"], 3 - n)
            self.assertIn(f"Intento {n} de 3", respuesta.json()["error"])

    def test_acceso_sin_token(self):
        self.assertEqual(self.post("gestion","obtener_obras",{}).status_code, 401)

    def test_bearer_obligatorio(self):
        token = self.iniciar()
        self.assertEqual(self.post("gestion","obtener_obras",{},token,prefijo="").status_code,401)

    def test_escritura_y_lectura_administrador(self):
        token = self.iniciar()
        r = self.post("gestion","agregar_obra",{"args":["Obra HTTP",""]},token)
        self.assertEqual(r.status_code,200)
        self.assertGreater(r.json()["resultado"],0)
        self.assertEqual(self.post("gestion","revision",{},token).status_code,200)

    def test_reintento_con_comprobante_http(self):
        token=self.iniciar()
        solicitud={"args":["Obra HTTP comprobante",""],"kwargs":{"solicitud_id":"a"*32}}
        a=self.post("gestion","agregar_obra",solicitud,token)
        b=self.post("gestion","agregar_obra",solicitud,token)
        self.assertEqual(a.status_code,200,a.content)
        self.assertEqual(a.json(),b.json())
        self.assertEqual(self.post("gestion","agregar_obra",{"args":["Otra obra",""],"kwargs":{"solicitud_id":"a"*32}},token).status_code,400)
        self.assertEqual(self.post("gestion","agregar_obra",{"args":["Obra",""],"kwargs":{"solicitud_id":"invalido"}},token).status_code,400)
        from sefel import database as db
        with db.obtener_conexion() as c:
            self.assertEqual(c.execute("SELECT count(*) FROM obras WHERE nombre=?",("Obra HTTP comprobante",)).fetchone()[0],1)
            self.assertTrue(c.execute("SELECT 1 FROM eventos_seguridad WHERE usuario=? AND evento=?",("prueba","Operación: agregar_obra")).fetchone())

    def test_gerencia_solo_lectura(self):
        from sefel import database as db
        db.crear_usuario("prueba_gerencia","Clave temporal gerencia","gerencia")
        token = self.iniciar("prueba_gerencia","Clave temporal gerencia")
        self.assertEqual(self.post("gestion","obtener_obras",{},token).status_code,200)
        self.assertEqual(self.post("gestion","agregar_obra",{"args":["Prohibida",""]},token).status_code,403)

    def test_validacion_servidor(self):
        token = self.iniciar()
        self.assertEqual(self.post("catalogo","agregar_recurso",{"args":["AUTO","Recurso","Material","kg",-1]},token).status_code,400)
        self.assertEqual(self.post("gestion","obtener_obras",{"args":[1]},token).status_code,400)
        self.assertEqual(self.post("gestion","obtener_rol_usuario",{},token).status_code,404)

    def test_cierre_revoca_token(self):
        token = self.iniciar()
        self.assertEqual(self.post("auth","logout",{},token).status_code,200)
        self.assertEqual(self.post("gestion","obtener_obras",{},token).status_code,401)


if __name__ == "__main__":
    unittest.main(verbosity=2)
