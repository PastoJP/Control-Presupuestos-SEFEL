# 3.1.6 — Recuperación del instalador de escritorio

> Registro histórico de una revisión anterior. Para el uso actual consulte LEEME_PRIMERO.txt y 22_instalacion_y_transicion.md.

> Registro histórico. La entrega actual se describe en 15_limpieza_y_apertura_316.md. Ya no se incluye el proyecto .iss ni su guía; la apertura después de Finalizar ahora es opcional.
Fecha: 19/12/2026

## Solicitud

Mantener el instalador gráfico que utilizaba SEFEL: encabezado rojo y blanco,
progreso, Instalar y Finalizar, acceso mediante doble clic y accesos directos.
No se deben modificar los módulos, las credenciales ni la base de datos.

## Implementación

La comparación de los SHA-256 de las versiones 3.1.3 y 3.1.4 mostró que sus
lanzadores eran idénticos. No se ha determinado el origen concreto de la
detección. Los binarios en cuarentena no se han reutilizado. En su lugar se
agregó un proyecto estándar Inno Setup 7 (Instalar_SEFEL.iss), que debe
compilarse en un equipo Windows limpio.

| Archivo | Responsabilidad |
| --- | --- |
| Instalar_SEFEL.iss | Define copia de código y datos de demostración, elección de destino nuevo, consulta del intérprete registrado, ejecución visible de la preparación y accesos normales de Windows. |
| instalador.py | Mantiene el diseño original, muestra porcentaje y devuelve un resultado de salida correcto solamente tras validar dependencias. Admite ser llamado por el asistente estándar. |
| verificar_instalacion.py | Comprueba importaciones y presencia de pythonw.exe dentro del entorno Windows. |
| probar_instalador_316.py | Simula confirmación manual y desde asistente, cancelación y fallo; verifica propiedades estáticas de la receta. |
| GUIA_COMPILAR_INSTALADOR.md | Instrucciones para compilar, validar, firmar y entregar el .exe final. |
| sefel/configuracion.py | Actualiza el identificador visible de versión a 3.1.6. |

La receta usa privilegios normales del usuario. No se añaden tareas de inicio,
exclusiones del antivirus, servicios de arranque, alteraciones de políticas de
ejecución ni reglas de firewall. Los accesos directos se crean mediante
[Icons], después de la preparación exitosa; los del escritorio son opcionales.
Los procesos se ejecutan de modo visible. No se inicia automáticamente SEFEL
al finalizar. El entorno usa el lock de la revisión 3.1.5 y conserva los hashes
de las dependencias.

## Resultado y límites

132 pruebas automatizadas aprobadas en el entorno de desarrollo Linux (incluida
simulación de la interfaz, no ventanas reales). Los módulos funcionales y la
base de demostración se conservan. Consulte resultado_316.txt.
No se ha compilado un ejecutable: el entorno actual no dispone de Inno Setup
Compiler ni de Windows. La receta está preparada, no se afirma que compile sin
errores antes de probarla en Windows. Tampoco se ha firmado ni verificado
ningún ejecutable de esta versión con Bitdefender.

Sigue abierta la incidencia de seguridad anterior. No se debe desactivar el
antivirus, añadir exclusiones, reutilizar archivos en cuarentena ni publicar
la distribución hasta completar la revisión. La firma no sustituye el análisis
de seguridad. No se garantiza que desaparezca una alerta.

Fuentes oficiales de Inno Setup:
- https://jrsoftware.org/inno-setup
- https://jrsoftware.org/inno-setup/documentation/topic_iconssection.htm
- https://jrsoftware.org/inno-setup/documentation/topic_scriptinstall.htm
- https://jrsoftware.org/inno-setup/documentation/topic_isxfunc_exec.htm
- https://jrsoftware.org/inno-setup/documentation/topic_setup_privilegesrequired.htm
