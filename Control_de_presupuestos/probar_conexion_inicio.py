"""Casos de estabilidad del iniciador, con HTTPS y procesos simulados."""
from pathlib import Path
import ssl
import unittest
from unittest.mock import Mock, patch

import conexion_inicio as inicio


class ConexionInicio(unittest.TestCase):
    def setUp(self):
        self.env = {"SEFEL_HOST": "127.0.0.1", "SEFEL_CERTIFICADO": "demo.pem"}
        self.raiz = Path("proyecto SEFEL")

    def test_servidor_existente_no_abre_otro_panel(self):
        with patch.object(inicio, "verificar_ronda", return_value=True), \
             patch.object(inicio.subprocess, "Popen") as abrir:
            self.assertTrue(inicio.preparar_conexion(self.env, True, self.raiz))
            abrir.assert_not_called()

    def test_cliente_nunca_crea_proceso_local(self):
        with patch.object(inicio, "verificar_ronda", return_value=False), \
             patch.object(inicio, "esperar_conexion", return_value=False) as esperar, \
             patch.object(inicio.subprocess, "Popen") as abrir:
            self.assertFalse(inicio.preparar_conexion(self.env, False, self.raiz))
            abrir.assert_not_called()
            esperar.assert_called_once_with("127.0.0.1", "demo.pem", None)

    def test_servidor_abre_supervisor_directo_una_vez(self):
        with patch.object(inicio, "verificar_ronda", return_value=False), \
             patch.object(inicio, "esperar_conexion", return_value=True) as esperar, \
             patch.object(inicio.sys, "platform", "linux"), \
             patch.object(inicio.subprocess, "Popen") as abrir:
            self.assertTrue(inicio.preparar_conexion(self.env, True, self.raiz))
            abrir.assert_called_once_with(
                [str(Path(inicio.sys.executable)), str(self.raiz / "iniciar_servidor.py")],
                cwd=self.raiz, env=dict(self.env, PYTHONUNBUFFERED="1"))
            esperar.assert_called_once_with("127.0.0.1", "demo.pem", abrir.return_value)

    def test_panel_finalizado_interrumpe_espera(self):
        p = Mock()
        p.poll.return_value = 1
        with patch.object(inicio, "verificar_ronda") as verificar:
            with self.assertRaises(inicio.ErrorArranque):
                inicio.esperar_conexion("127.0.0.1", "demo.pem", p)
            verificar.assert_not_called()

    def test_panel_finalizado_tras_verificacion_no_es_exito(self):
        p = Mock()
        p.poll.side_effect = [None, 1]
        with patch.object(inicio, "verificar_ronda", return_value=True):
            with self.assertRaises(inicio.ErrorArranque):
                inicio.esperar_conexion("127.0.0.1", "demo.pem", p)

    def test_fin_del_plazo_no_es_exito(self):
        self.assertFalse(inicio.esperar_conexion("127.0.0.1", "demo.pem", plazo=0))

    def test_tres_identidades_en_una_ronda(self):
        objetos = []
        for _, servicio in inicio.SERVICIOS:
            respuesta = Mock(status=200)
            respuesta.read.return_value = (
                '{"estado":"activo","servicio":"' + servicio + '"}'
            ).encode()
            cm = Mock()
            cm.__enter__ = Mock(return_value=respuesta)
            cm.__exit__ = Mock(return_value=False)
            objetos.append(cm)
        with patch.object(inicio.ssl.SSLContext, "load_verify_locations") as cargar, \
             patch.object(inicio.urllib.request, "build_opener") as constructor:
            constructor.return_value.open.side_effect = objetos
            self.assertTrue(inicio.verificar_ronda("127.0.0.1", "demo.pem"))
            cargar.assert_called_once_with(cafile="demo.pem")
            manejador = constructor.call_args.args[1]
            contexto = manejador._context
            self.assertEqual(contexto.verify_mode, ssl.CERT_REQUIRED)
            self.assertTrue(contexto.check_hostname)
            self.assertEqual(contexto.minimum_version, ssl.TLSVersion.TLSv1_2)
            self.assertEqual(constructor.return_value.open.call_count, 3)

    def test_certificado_invalido_falla_sin_conectar(self):
        with patch.object(inicio.ssl.SSLContext, "load_verify_locations",
                          side_effect=ssl.SSLError("certificado de prueba inválido")), \
             patch.object(inicio.urllib.request, "build_opener") as constructor:
            self.assertFalse(inicio.verificar_ronda("127.0.0.1", "demo.pem"))
            constructor.assert_not_called()

    def test_servicio_equivocado_no_cuenta_como_exito(self):
        respuesta = Mock(status=200)
        respuesta.read.return_value = b'{"estado":"activo","servicio":"gestion"}'
        with patch.object(inicio.ssl.SSLContext, "load_verify_locations"), \
             patch.object(inicio.urllib.request, "build_opener") as constructor:
            cm = constructor.return_value.open.return_value
            cm.__enter__ = Mock(return_value=respuesta)
            cm.__exit__ = Mock(return_value=False)
            self.assertFalse(inicio.verificar_ronda("127.0.0.1", "demo.pem"))

    def test_redireccion_no_se_sigue(self):
        self.assertIsNone(inicio.SinRedireccion().redirect_request(
            Mock(), Mock(), 302, "", {}, "https://otro.example/"))

if __name__ == "__main__":
    unittest.main(verbosity=2)
