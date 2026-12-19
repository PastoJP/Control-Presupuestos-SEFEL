# SEFEL 3.1.6 — Corrección y revisión del arranque
Fecha: 19/12/2026

## Incidencia observada

En Windows 11, Bitdefender Advanced Threat Defense señaló pythonw.exe
mientras ejecutaba servidor_panel.py. La cadena contenía el instalador
original, los intérpretes de Python 3.13 y su entorno virtual, y whoami.exe.
El archivo iniciar_servidor.py entregado por el usuario coincide byte a byte
con el del ZIP anterior. No se recibió servidor_inicio.log. El registro del
panel anterior se abría después de comprobar la carpeta privada, por lo que
un fallo anterior a ese punto podía no dejar registro.

La detección no demuestra por sí sola qué operación la provocó ni que sea un
falso positivo. No se reproduce el comportamiento de un archivo en cuarentena.
No se modifica el antivirus ni se reemplaza el lanzador para eludirlo.
El binario anterior queda fuera de la entrega hasta que se revise.

## Cambios y propósito

| Archivo | Cambio y motivo |
|---|---|
| servidor/secretos.py | No acepta una carpeta existente sin verificar permisos; retira solo carpetas nuevas y vacías ante error, sin tocar claves anteriores. |
| servidor/permisos_windows.py | Usa whoami e icacls con rutas de herramientas del sistema y tiempos máximos, lee el descriptor NTFS y exige DACL protegida, propietario aceptado y permisos esperados. |
| servidor_panel.py | Abre el registro antes de preparar permisos, registra etapas y errores técnicos sin secretos, conserva referencia al proceso e impide paneles duplicados. |
| iniciar_servidor.py | Registra servicios iniciados y salidas, acota esperas de cierre y garantiza intento de cierre incluso si falla el programador de respaldos. |
| lanzador.py | Acota la duración de verificaciones y orienta al registro sin afirmar una conexión exitosa. |
| probar_arranque_revision.py | Simula errores de ACL, reintentos, enlace, fallo al iniciar supervisor, bloqueo de panel y cierre de procesos. |
| herramientas_pruebas.py | Incluye las nuevas pruebas en el conjunto de regresión. |

La lectura usa GetNamedSecurityInfoW y GetSecurityDescriptorControl de la API
Windows y comprueba los permisos de la carpeta raíz. No equivale a una
auditoría exhaustiva de los ACL de datos preexistentes. La política se
mantiene estricta: una DACL distinta se rechaza; un responsable debe revisar
los permisos de instalaciones existentes, especialmente con datos reales.
No se borran ni se regeneran claves automáticamente. Las herramientas
whoami e icacls no se eliminaron; se registran fallos y no se ignoran errores.
No se cambian el código de autenticación, el TLS, la separación de servicios
ni las operaciones de negocio. No hay cambios de esquema de base.

Referencias técnicas:
- https://learn.microsoft.com/es-es/windows/win32/api/aclapi/nf-aclapi-getnamedsecurityinfow
- https://learn.microsoft.com/en-us/windows/win32/SecAuthZ/security-descriptor-control
- https://www.bitdefender.com/consumer/support/answer/29358/

## Verificación y límites

Las pruebas nuevas simulan los permisos de Windows y la creación/control
de procesos; no ejecutan el binario señalado. No prueban la API NTFS real.
Los resultados y las omisiones se detallan en resultado_revision_arranque.txt.
Se mantienen los módulos de negocio y sefel.db de la última versión.
No se incluye el entorno virtual, base central, claves ni ejecutables.
Conservamos el asistente gráfico y la casilla de apertura en el código,
no se entrega una aplicación Windows lista para ejecutar.

Pendientes antes de publicar:
1. Veredicto de Bitdefender, análisis del equipo y revisión de la procedencia
   del Python utilizado y del ejecutable original.
2. Validación real de creación y lectura de permisos NTFS en Windows 11:
   carpeta nueva, carpeta existente válida e inválida, interrupción,
   cuenta estándar y permisos no esperados. No usar datos de producción.
3. Prueba de instalación y apertura tras preparar un paquete revisado.
4. Verificar los tres microservicios, comunicación TLS, cierre ordenado,
   acceso administración/gerencia, persistencia y respaldo/restauración.
5. Completar las pruebas Django que el entorno de revisión no ejecutó.
