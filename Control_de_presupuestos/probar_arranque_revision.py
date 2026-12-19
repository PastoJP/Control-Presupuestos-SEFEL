"""Pruebas del arranque seguro con proceso y ACL simulados; no abren servicios."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import unittest
from unittest.mock import Mock, patch

import iniciar_servidor
from servidor import permisos_windows as permisos, secretos

SID = "S-1-5-21-100-200-300-1001"


def regla(sid, tipo=0, flags=3, mascara=permisos.CONTROL_TOTAL):
    return tipo, flags, mascara, sid


class Permisos(unittest.TestCase):
    def setUp(self):
        self.reglas = [regla(SID), regla(permisos.SYSTEM)]

    def test_regla_correcta(self):
        permisos.comprobar_reglas(SID, True, self.reglas, SID)

    def test_rechaza_dacl_no_protegida(self):
        with self.assertRaises(RuntimeError):
            permisos.comprobar_reglas(SID, False, self.reglas, SID)

    def test_rechaza_propietario_ajeno(self):
        with self.assertRaises(RuntimeError):
            permisos.comprobar_reglas("S-1-1-0", True, self.reglas, SID)

    def test_rechaza_otros_usuarios(self):
        with self.assertRaises(RuntimeError):
            permisos.comprobar_reglas(SID, True, self.reglas + [regla("S-1-1-0")], SID)

    def test_rechaza_regla_incompleta(self):
        for reglas in ([regla(SID)], [regla(SID, flags=8), regla(permisos.SYSTEM)],
                       [regla(SID, tipo=1), regla(permisos.SYSTEM)],
                       [regla(SID, mascara=1), regla(permisos.SYSTEM)]):
            with self.subTest(reglas=reglas), self.assertRaises(RuntimeError):
                permisos.comprobar_reglas(SID, True, reglas, SID)

    def test_directorio_nuevo_se_configura_y_verifica(self):
        with TemporaryDirectory() as tmp:
            ruta = Path(tmp) / ".sefel-private"
            with patch.object(permisos, "sid_usuario", return_value=SID), \
                 patch.object(permisos, "configurar_acl") as aplicar, \
                 patch.object(permisos, "verificar_acl") as comprobar:
                secretos._preparar_windows(ruta)
                aplicar.assert_called_once_with(ruta, SID)
                comprobar.assert_called_once_with(ruta, SID)
                self.assertTrue(ruta.is_dir())

    def test_fallo_de_configuracion_no_deja_carpeta_nueva_vacia(self):
        with TemporaryDirectory() as tmp:
            ruta = Path(tmp) / ".sefel-private"
            with patch.object(permisos, "sid_usuario", return_value=SID), \
                 patch.object(permisos, "configurar_acl", side_effect=subprocess.CalledProcessError(1, ["icacls"])), \
                 patch.object(permisos, "verificar_acl") as verificar:
                with self.assertRaises(subprocess.CalledProcessError):
                    secretos._preparar_windows(ruta)
                verificar.assert_not_called()
                self.assertFalse(ruta.exists())

    def test_existente_con_clave_no_se_borra_ni_reconfigura_si_falla(self):
        with TemporaryDirectory() as tmp:
            ruta = Path(tmp) / ".sefel-private"
            ruta.mkdir()
            clave = ruta / "clave.test"
            clave.write_bytes(b"datos de prueba")
            with patch.object(permisos, "sid_usuario", return_value=SID), \
                 patch.object(permisos, "configurar_acl") as aplicar, \
                 patch.object(permisos, "verificar_acl", side_effect=RuntimeError("ACL incorrecta")) as verificar:
                for _ in range(2):
                    with self.assertRaises(RuntimeError):
                        secretos._preparar_windows(ruta)
                aplicar.assert_not_called()
                self.assertEqual(verificar.call_count, 2)
                self.assertEqual(clave.read_bytes(), b"datos de prueba")

    def test_el_reintento_no_confia_en_carpeta_residual(self):
        with TemporaryDirectory() as tmp:
            ruta = Path(tmp) / ".sefel-private"
            ruta.mkdir()
            with patch.object(permisos, "sid_usuario", return_value=SID), \
                 patch.object(permisos, "configurar_acl") as aplicar, \
                 patch.object(permisos, "verificar_acl", side_effect=RuntimeError("ACL incorrecta")):
                with self.assertRaises(RuntimeError):
                    secretos._preparar_windows(ruta)
                aplicar.assert_not_called()

    def test_rechaza_enlace_a_carpeta(self):
        with TemporaryDirectory() as tmp:
            original = Path(tmp) / "original"
            original.mkdir()
            enlace = Path(tmp) / "privada"
            try:
                enlace.symlink_to(original, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("El entorno no permite crear enlaces.")
            with patch.object(permisos, "sid_usuario", return_value=SID):
                with self.assertRaises(RuntimeError):
                    secretos._preparar_windows(enlace)


class Supervisor(unittest.TestCase):
    def proceso(self):
        p = Mock(pid=123, returncode=0)
        p.poll.return_value = None
        return p

    def test_detiene_todos_aunque_falle_uno(self):
        primero, segundo = self.proceso(), self.proceso()
        primero.terminate.side_effect = OSError("fallo simulado")
        segundo.poll.side_effect = [None, 0]
        with self.assertRaises(RuntimeError):
            iniciar_servidor.detener_procesos([primero, segundo])
        segundo.terminate.assert_called_once()
        segundo.wait.assert_called_once_with(timeout=10)

    def test_esperas_acotadas(self):
        p = self.proceso()
        p.wait.side_effect = [subprocess.TimeoutExpired("servicio", 10), 0]
        p.poll.side_effect = [None, 0]
        iniciar_servidor.detener_procesos([p])
        p.kill.assert_called_once()
        self.assertEqual(p.wait.call_count, 2)

    def test_no_termina_proceso_ya_detenido(self):
        p = self.proceso()
        p.poll.return_value = 0
        iniciar_servidor.detener_procesos([p])
        p.terminate.assert_not_called()
        p.wait.assert_called_once_with(timeout=10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
