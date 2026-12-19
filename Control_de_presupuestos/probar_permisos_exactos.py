"""Regresión de DACL exacta para carpetas nuevas; Win32 simulado."""
from pathlib import Path
from tempfile import TemporaryDirectory
import ctypes
import unittest
from unittest.mock import Mock, patch

from servidor import permisos_windows as permisos

SID = "S-1-5-21-100-200-300-1001"


class ACLExacta(unittest.TestCase):
    def test_solo_usuario_y_system(self):
        sddl = permisos.descriptor_privado(SID)
        self.assertEqual(sddl, "D:P(A;OICI;0x001f01ff;;;S-1-5-18)"
                               "(A;OICI;0x001f01ff;;;S-1-5-21-100-200-300-1001)")
        with self.assertRaises(RuntimeError):
            permisos.descriptor_privado("usuario")

    def test_configura_directorio_vacio(self):
        with TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "prueba"
            ruta.mkdir()
            with patch.object(permisos, "aplicar_descriptor") as aplicar:
                permisos.configurar_acl(ruta, SID)
                aplicar.assert_called_once_with(ruta, permisos.descriptor_privado(SID))

    def test_no_modifica_carpetas_con_datos(self):
        with TemporaryDirectory() as temporal:
            ruta = Path(temporal)
            datos = ruta / "datos"
            datos.write_bytes(b"preservar")
            with patch.object(permisos, "aplicar_descriptor") as aplicar:
                with self.assertRaises(RuntimeError):
                    permisos.configurar_acl(ruta, SID)
                aplicar.assert_not_called()
            self.assertEqual(datos.read_bytes(), b"preservar")

    def win32(self, dacl=456, resultado=0):
        """Simula las salidas de punteros y el código del API."""
        advapi, kernel = Mock(), Mock()
        def construir(sddl, revision, descriptor, tamano):
            descriptor._obj.value = 123
            return 1
        def obtener(descriptor, presente, lista, predeterminada):
            presente._obj.value = 1
            lista._obj.value = dacl
            return 1
        advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW.side_effect = construir
        advapi.GetSecurityDescriptorDacl.side_effect = obtener
        advapi.SetNamedSecurityInfoW.return_value = resultado
        return advapi, kernel

    def test_reemplaza_dacl_y_protege_herencia(self):
        advapi, kernel = self.win32()
        with patch.object(ctypes, "WinDLL", side_effect=[advapi, kernel], create=True):
            permisos.aplicar_descriptor(Path("prueba"), permisos.descriptor_privado(SID))
        argumentos = advapi.SetNamedSecurityInfoW.call_args.args
        self.assertEqual(argumentos[:5], ("prueba", 1, 0x80000004, None, None))
        self.assertEqual(argumentos[5].value, 456)
        self.assertIsNone(argumentos[6])
        kernel.LocalFree.assert_called_once()
        self.assertEqual(kernel.LocalFree.call_args.args[0].value, 123)

    def test_dacl_nula_no_se_aplica(self):
        advapi, kernel = self.win32(dacl=None)
        with patch.object(ctypes, "WinDLL", side_effect=[advapi, kernel], create=True):
            with self.assertRaises(RuntimeError):
                permisos.aplicar_descriptor(Path("prueba"), permisos.descriptor_privado(SID))
        advapi.SetNamedSecurityInfoW.assert_not_called()
        kernel.LocalFree.assert_called_once()

    def test_error_windows_no_se_ignora(self):
        advapi, kernel = self.win32(resultado=5)
        with patch.object(ctypes, "WinDLL", side_effect=[advapi, kernel], create=True), \
             patch.object(ctypes, "WinError", side_effect=lambda n: OSError(n, "prueba"), create=True):
            with self.assertRaises(OSError):
                permisos.aplicar_descriptor(Path("prueba"), permisos.descriptor_privado(SID))
        kernel.LocalFree.assert_called_once()

    def test_verificador_sigue_rechazando_extra(self):
        reglas = [(0, 3, permisos.CONTROL_TOTAL, identidad)
                  for identidad in (SID, permisos.SYSTEM)]
        permisos.comprobar_reglas(SID, True, reglas, SID)
        with self.assertRaises(RuntimeError):
            permisos.comprobar_reglas(SID, True, reglas + [(0, 3, permisos.CONTROL_TOTAL, "S-1-1-0")], SID)


if __name__ == "__main__":
    unittest.main(verbosity=2)
