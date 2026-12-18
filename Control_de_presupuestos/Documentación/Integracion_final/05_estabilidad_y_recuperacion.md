# Actualización de estabilidad y recuperación

## Objetivo
Corregir el defecto observado en la restauración de respaldos durante la
prueba CP-017, además de prevenir errores de integridad, navegación,
autenticación y exportación, sin eliminar funcionalidades del proyecto.

## Diagnóstico y corrección
El error WinError 32 reportado durante la restauración coincide con el uso
de `with sqlite3.connect(...)` sin cierre explícito. El contexto de SQLite
gestiona la transacción, pero no cierra necesariamente el descriptor. En
Windows, un descriptor abierto puede impedir `os.replace()` y la eliminación
del archivo temporal. Se utiliza `contextlib.closing` para los respaldos
y una subclase compatible de sqlite3.Connection para cerrar las conexiones
gestionadas por contexto en el resto del código.

La restauración utiliza una copia temporal única en el mismo directorio,
verifica tablas, columnas esenciales, integridad y relaciones, invalida
sesiones antiguas, crea una copia previa y publica con reemplazo atómico.
Se conserva el archivo original si una copia, verificación o reemplazo
falla. El bloqueo de procesos es mantenido por el sistema operativo:
iniciador y servicios adquieren marcadores separados y la restauración
requiere que todos estén libres. No elimina archivos de transacciones.

## Módulos intervenidos
| Archivo | Cambio |
| --- | --- |
| respaldos.py | Copias, verificación, restauración, limpieza y recuperación segura. |
| sefel/bloqueo_archivos.py | Exclusión mutua local en Windows y plataformas POSIX. |
| iniciar_servidor.py / manage.py | Arranque protegido, supervisión y cierre de procesos. |
| sefel/database.py | Cierre determinista, protección del código en ediciones, manejo de errores. |
| sefel/cotizaciones.py | Migración transaccional. |
| servidor/seguridad.py | Constantes y bloqueo de acceso, expiración y revocación de sesiones. |
| servidor/views.py / settings.py | Errores HTTP controlados, autorización, tamaño máximo JSON, lectura consistente de revisión. |
| sefel/cliente_api.py / sincronizacion.py | Diferenciación de errores, revisión al recuperar conexión, evita reintentar escrituras a ciegas. |
| sefel/login.py / reportes_view.py | Temporizador único, sesión vigente en reportes. |
| sefel/validaciones.py / asistente_view.py | Validaciones precisas, selección, cancelación y botones del asistente. |
| sefel/archivo_pdf.py / reportes.py / pdf_cotizacion.py | Exportación temporal con publicación tras comprobar el archivo. |
| app.py | Manejo de fallos inesperados y registro local limitado. |
| cambiar_clave.py | Cambio local de contraseña y revocación de sesiones. |
| verificar_servicios.py | Verifica la identidad de cada servicio, no solo el estado HTTP. |
| probar_estabilidad.py / probar_api.py / Probar_SEFEL.bat | Nuevos casos de regresión. |

## Pruebas y evidencia
Se ejecutaron 39 entradas de unittest: 33 satisfactorias, 6 omitidas
porque Django no está instalado en el entorno de revisión. El conjunto
anterior contiene algunos casos heredados repetidos. La ejecución no
reemplaza la validación de los 20 casos académicos ni constituye evidencia
de pruebas manuales en Windows 11.

Las nuevas pruebas incluyen restauración real sobre una copia temporal,
conservación de datos, rechazo de respaldos dañados, fallo simulado de
reemplazo, protección con un proceso activo, códigos estables, sesión
concurrente, revocación, expiración, validación de entrada y exportaciones.
El código original de la base `sefel.db` no fue modificado.

## Pruebas manuales pendientes
- CP-017: crear copia en Windows 11, registrar una obra de prueba, detener el
  servidor, restaurar la copia, reiniciar y verificar que esa obra no existe
  y que la copia previa conserva la información posterior.
- CP-018: detener y reiniciar los servicios; comprobar que desaparece la
  indicación «Sin conexión» al recuperarse la comunicación.
- CP-019 y CP-020: comprobar botones, cancelación, validaciones y navegación
  del asistente a resolución normal y reducida.
- Repetir inicio de sesión, bloqueo de 60 segundos, roles, sesión duplicada,
  sincronización desde dos equipos y los cinco reportes.
- Ejecutar Probar_SEFEL.bat con las dependencias instaladas en Windows.

No se certifica que el software sea infalible. Continúan pendientes HTTPS,
MFA, endurecimiento del despliegue, control de acceso a los archivos del
servidor, auditoría de seguridad externa y una política de respaldo fuera
del equipo. El entorno de revisión no cuenta con Django ni con Windows 11,
por lo que no se confirman aún esas pruebas de integración y plataforma.
