"""Configuración y lectura de permisos NTFS de los secretos de la instalación.

Se identifica al usuario con whoami y se establece una DACL completa y
protegida mediante la API de seguridad de Windows, únicamente para carpetas
nuevas y vacías. La lectura posterior comprueba el resultado real.
No se cambian políticas del sistema, no se conceden exclusiones de antivirus
ni se reparan automáticamente los permisos de carpetas con datos existentes.
"""
from functools import lru_cache
from pathlib import Path
import csv
import ctypes
import os
import re
import stat
import subprocess

SYSTEM = "S-1-5-18"
ADMINISTRADORES = "S-1-5-32-544"
CONTROL_TOTAL = 0x001F01FF
HERENCIA_ARCHIVOS_CARPETAS = 0x03
DACL_PROTEGIDA = 0x1000
SID_RE = re.compile(r"S-1-\d+(?:-\d+)+\Z")


def herramienta(nombre):
    """Usa la ubicación de las herramientas del propio sistema, no PATH."""
    raiz = Path(os.environ["SystemRoot"])
    if not raiz.is_absolute() or nombre not in ("whoami.exe", "icacls.exe"):
        raise RuntimeError("No se pudo verificar la herramienta de permisos de Windows.")
    ruta = raiz / "System32" / nombre
    if not ruta.is_file():
        raise RuntimeError("Falta una herramienta de permisos de Windows.")
    return str(ruta)


@lru_cache(maxsize=1)
def sid_usuario():
    """Identifica la cuenta que ejecuta la instalación (SID, no nombre traducido)."""
    salida = subprocess.check_output(
        [herramienta("whoami.exe"), "/user", "/fo", "csv", "/nh"],
        text=True, encoding="oem", stderr=subprocess.PIPE, timeout=15,
    )
    try:
        filas = list(csv.reader(salida.splitlines()))
        sid = filas[0][1].strip()
    except (IndexError, csv.Error) as error:
        raise RuntimeError("No se pudo obtener la identidad de Windows.") from error
    if len(filas) != 1 or not SID_RE.fullmatch(sid):
        raise RuntimeError("La identidad de Windows no es válida.")
    return sid


def descriptor_privado(sid):
    """Construye una DACL exacta para el usuario actual y SYSTEM.

    D:P impide heredar permisos de la carpeta del proyecto; OICI permite
    que los archivos y subdirectorios futuros hereden estos dos permisos.
    Se expresa la máscara completa de archivos, no permisos genéricos.
    """
    if not SID_RE.fullmatch(sid):
        raise RuntimeError("Identidad de Windows inválida.")
    return "D:P" + "".join(
        f"(A;OICI;0x{CONTROL_TOTAL:08x};;;{identidad})"
        for identidad in sorted({sid, SYSTEM})
    )


def aplicar_descriptor(ruta, sddl):
    """Aplica únicamente la DACL de una nueva carpeta mediante Win32.

    El descriptor se convierte con la API del sistema. Nunca se aplica
    una DACL nula. El propietario, SACL y políticas del sistema no cambian.
    """
    from ctypes import wintypes

    ptr = ctypes.c_void_p
    pptr = ctypes.POINTER(ptr)
    advapi = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
    kernel = ctypes.WinDLL("Kernel32.dll", use_last_error=True)

    construir = advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW
    construir.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, pptr,
                           ctypes.POINTER(wintypes.ULONG))
    construir.restype = wintypes.BOOL
    obtener = advapi.GetSecurityDescriptorDacl
    obtener.argtypes = (ptr, ctypes.POINTER(wintypes.BOOL), pptr,
                         ctypes.POINTER(wintypes.BOOL))
    obtener.restype = wintypes.BOOL
    establecer = advapi.SetNamedSecurityInfoW
    establecer.argtypes = (wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD,
                            ptr, ptr, ptr, ptr)
    establecer.restype = wintypes.DWORD
    liberar = kernel.LocalFree
    liberar.argtypes = (ptr,)
    liberar.restype = ptr

    descriptor = ptr()
    try:
        if not construir(sddl, 1, ctypes.byref(descriptor), None):
            raise ctypes.WinError(ctypes.get_last_error())
        if not descriptor.value:
            raise RuntimeError("No se pudo construir el descriptor privado.")
        presente, predeterminada, dacl = wintypes.BOOL(), wintypes.BOOL(), ptr()
        if not obtener(descriptor, ctypes.byref(presente), ctypes.byref(dacl),
                       ctypes.byref(predeterminada)):
            raise ctypes.WinError(ctypes.get_last_error())
        if not presente.value or not dacl.value:
            raise RuntimeError("La lista de permisos privada no es válida.")

        # DACL_SECURITY_INFORMATION | PROTECTED_DACL_SECURITY_INFORMATION.
        # SE_FILE_OBJECT = 1. Se sustituye la DACL completa de este objeto,
        # en vez de añadir los dos permisos sobre reglas explícitas previas.
        codigo = establecer(str(ruta), 1, 0x80000004, None, None, dacl, None)
        if codigo:
            raise ctypes.WinError(codigo)
    finally:
        if descriptor.value:
            liberar(descriptor)


def configurar_acl(ruta, sid):
    """Restringe solamente el directorio recién creado, vacío y normal.

    La llamada desde secretos.py ocurre solo cuando se acaba de crear.
    Si existía una regla explícita adicional, no se conserva al construir
    la nueva DACL. La comprobación estricta posterior sigue siendo obligatoria.
    """
    ruta = Path(ruta)
    datos = ruta.lstat()
    if (not stat.S_ISDIR(datos.st_mode) or stat.S_ISLNK(datos.st_mode)
            or getattr(datos, "st_file_attributes", 0) & 0x400
            or any(ruta.iterdir())):
        raise RuntimeError("Solo se puede configurar un directorio nuevo y vacío.")
    aplicar_descriptor(ruta, descriptor_privado(sid))


def comprobar_reglas(propietario, protegida, reglas, sid):
    """Acepta solo control total explícito del usuario y SYSTEM en la carpeta.

    El propietario también importa: un tercero propietario podría cambiar
    posteriormente la DACL. Las reglas desconocidas o incompletas se rechazan.
    Administradores es un propietario permitido de Windows, no un permiso
    adicional concedido por esta función.
    """
    esperados = {sid, SYSTEM}
    if not protegida or propietario not in esperados | {ADMINISTRADORES}:
        raise RuntimeError("La carpeta privada no tiene una DACL protegida o un propietario válido.")
    vistos = set()
    for tipo, flags, mascara, principal in reglas:
        # Mensajes precisos para diagnóstico, sin registrar SID de usuarios.
        if tipo != 0:
            raise RuntimeError("La carpeta privada contiene un tipo de permiso no admitido.")
        if flags != HERENCIA_ARCHIVOS_CARPETAS:
            raise RuntimeError(f"Herencia de un permiso incorrecta (flags={flags:#x}).")
        if mascara != CONTROL_TOTAL:
            raise RuntimeError(f"Máscara de permiso inesperada ({mascara:#x}).")
        if principal not in esperados:
            raise RuntimeError("La carpeta privada contiene un permiso para otra identidad.")
        if principal in vistos:
            raise RuntimeError("La carpeta privada contiene permisos duplicados.")
        vistos.add(principal)
    if vistos != esperados:
        raise RuntimeError("Faltan permisos necesarios en la carpeta privada.")


def leer_descriptor(ruta):
    """Lee propietario, DACL y ACEs con API de solo lectura de Windows.

    GetNamedSecurityInfoW reserva el descriptor; se libera con LocalFree.
    Un error o DACL nula nunca se interpreta como una comprobación exitosa.
    """
    from ctypes import wintypes

    ptr = ctypes.c_void_p
    pptr = ctypes.POINTER(ptr)
    advapi = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
    kernel = ctypes.WinDLL("Kernel32.dll", use_last_error=True)
    obtener = advapi.GetNamedSecurityInfoW
    obtener.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                         pptr, pptr, pptr, pptr, pptr)
    obtener.restype = wintypes.DWORD
    control = advapi.GetSecurityDescriptorControl
    control.argtypes = (ptr, ctypes.POINTER(wintypes.WORD), ctypes.POINTER(wintypes.DWORD))
    control.restype = wintypes.BOOL
    get_ace = advapi.GetAce
    get_ace.argtypes = (ptr, wintypes.DWORD, pptr)
    get_ace.restype = wintypes.BOOL
    convertir = advapi.ConvertSidToStringSidW
    convertir.argtypes = (ptr, pptr)
    convertir.restype = wintypes.BOOL
    liberar = kernel.LocalFree
    liberar.argtypes = (ptr,)
    liberar.restype = ptr

    def texto_sid(direccion):
        texto = ptr()
        if not convertir(direccion, ctypes.byref(texto)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return ctypes.wstring_at(texto.value)
        finally:
            liberar(texto)

    class ACL(ctypes.Structure):
        _fields_ = [("revision", ctypes.c_ubyte), ("reservado", ctypes.c_ubyte),
                    ("tamano", wintypes.WORD), ("cantidad", wintypes.WORD),
                    ("reservado2", wintypes.WORD)]

    class ACE(ctypes.Structure):
        _fields_ = [("tipo", ctypes.c_ubyte), ("flags", ctypes.c_ubyte),
                    ("tamano", wintypes.WORD), ("mascara", wintypes.DWORD)]

    propietario, dacl, descriptor = ptr(), ptr(), ptr()
    codigo = obtener(str(ruta), 1, 0x00000005, ctypes.byref(propietario), None,
                     ctypes.byref(dacl), None, ctypes.byref(descriptor))
    if codigo:
        raise ctypes.WinError(codigo)
    try:
        if not descriptor.value or not propietario.value or not dacl.value:
            raise RuntimeError("Descriptor de seguridad incompleto.")
        bits, revision = wintypes.WORD(), wintypes.DWORD()
        if not control(descriptor, ctypes.byref(bits), ctypes.byref(revision)):
            raise ctypes.WinError(ctypes.get_last_error())
        acl = ctypes.cast(dacl, ctypes.POINTER(ACL)).contents
        reglas = []
        for indice in range(acl.cantidad):
            ace = ptr()
            if not get_ace(dacl, indice, ctypes.byref(ace)):
                raise ctypes.WinError(ctypes.get_last_error())
            if not ace.value:
                raise RuntimeError("Regla de seguridad inexistente.")
            # Solo ACCESS_ALLOWED_ACE: cabecera de 4 bytes, máscara de 4 bytes
            # y SID variable. Otros tipos no tienen ese mismo formato.
            tipo = ctypes.c_ubyte.from_address(ace.value).value
            if tipo != 0:
                raise RuntimeError("Tipo de regla de seguridad no permitido.")
            info = ctypes.cast(ace, ctypes.POINTER(ACE)).contents
            if info.tamano < ctypes.sizeof(ACE) + 8:
                raise RuntimeError("Regla de seguridad incompleta.")
            reglas.append((info.tipo, info.flags, info.mascara,
                           texto_sid(ptr(ace.value + ctypes.sizeof(ACE)))))
        return texto_sid(propietario), bool(bits.value & DACL_PROTEGIDA), reglas
    finally:
        if descriptor.value:
            liberar(descriptor)


def verificar_acl(ruta, sid):
    """Comprueba los permisos realmente aplicados; no los cambia."""
    comprobar_reglas(*leer_descriptor(ruta), sid)
