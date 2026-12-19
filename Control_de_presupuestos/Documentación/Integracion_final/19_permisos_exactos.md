# SEFEL 3.1.6 — Configuración exacta de permisos
Fecha: 19/12/2026

El usuario verificó que la preparación de permisos funciona en una carpeta
temporal, pero falla en una carpeta nueva dentro de SEFEL con RuntimeError
en comprobar_reglas. La comprobación posterior está detectando una DACL
diferente a la esperada; no se dispone del descriptor real ni del detalle
de qué regla produjo el rechazo. El instalador y el inicio del supervisor
no son el origen de ese error concreto.

## Corrección
- servidor/permisos_windows.py: en lugar de conceder permisos sobre la
  DACL anterior, construye el descriptor protegido con las dos identidades
  permitidas y sustituye la DACL completa mediante SetNamedSecurityInfoW.
- Se restringe la configuración a una carpeta nueva y vacía. El flujo
  existente de secretos.py solo configura las carpetas que acaba de crear.
- Conserva la comprobación de propietario, DACL protegida, tipos de ACE,
  herencia, máscara y las dos identidades esperadas. No acepta DACL nula.
- No modifica claves, bases, propietarios, SACL ni políticas del antivirus.
- Mejora los mensajes de error de la validación sin registrar identidades.
- Se conserva la revisión del iniciador y todos los módulos de negocio.

## Validación
Se probaron la construcción del descriptor, las llamadas Win32 simuladas,
el rechazo de DACL nula, errores de Windows y carpetas con datos, además
del conjunto de regresión. Se debe repetir en Windows la prueba de carpeta
vacía dentro del proyecto. No se han probado Windows ni Bitdefender en
este entorno. No reutilice elementos en cuarentena ni desactive protección.

Referencias:
https://learn.microsoft.com/windows/win32/api/aclapi/nf-aclapi-setnamedsecurityinfow
https://learn.microsoft.com/en-us/windows/win32/secauthz/security-descriptor-string-format
