# Revisión de distribución 3.1.5 — 19/12/2026

## Incidencia observada

Las capturas de Bitdefender de las versiones 3.1.3 y 3.1.4 indican cuarentena de
Instalar_SEFEL.exe, SEFEL.exe, verificar_servicios.py, requirements.txt,
crear_accesos.ps1 y entradas de compatibilidad de Windows. Advanced Threat
Defense registró SuspiciousBehavior.E6D6CCD51547D16B.

Una detección de comportamiento no identifica por sí sola qué instrucción ni
qué archivo causó el incidente. No se dispone de la línea de tiempo completa,
un análisis del equipo, ni un dictamen del fabricante. No se puede asegurar que
se trate de un falso positivo. La incidencia permanece abierta.

## Cambios y finalidad

| Elemento | Revisión |
| --- | --- |
| Lanzadores propios Windows | Retirados de esta distribución, incluido su código C. No se redistribuyen binarios propios sin firma y validación. |
| crear_accesos.ps1 | Retirado; no se modifica la política de ejecución ni se crean accesos automáticamente. |
| instalador.py | Usa el intérprete oficial, entorno .venv, argumentos explícitos, progreso, registro de instalación y Finalizar. No inicia SEFEL automáticamente. |
| requirements-windows.lock | 16 paquetes directos y transitivos fijados; 22 hashes de ruedas Windows x64, Python 3.12/3.13/3.14. |
| verificar_instalacion.py | Verifica importaciones necesarias; pip check verifica las relaciones de dependencias. |
| lanzador.py | Comprueba tres servicios mediante script visible; utiliza el mismo intérprete y solicita habilitación expresa de la red. |
| servidor_panel.py | Conserva supervisión y detención ordenada; utiliza el intérprete del entorno. |
| servidor/secretos.py | Conserva la protección de las claves por permisos de Windows; no se modifican las credenciales. |
| verificar_servicios.py | Añade opción explícita de comprobación única antes de arrancar el servidor. |
| sefel/reportes_view.py y sefel/interfaz_profesional.py | Mensajes de instalación/restauración actualizados. |

El uso de hashes reduce el riesgo de sustituir una dependencia por otra, pero no
demuestra que una dependencia o el proyecto estén libres de amenazas.
Las ruedas no se incluyen en el ZIP. Python y pip deben proceder de fuentes
confiables. Se conserva la base de demostración sin cambios y no se entrega
servidor.db, certificado privado, entorno instalado ni datos reales.

No se han ocultado, renombrado o reempaquetado binarios señalados. No se plantea
desactivar, poner en exclusiones ni eludir las protecciones.

## Comprobaciones realizadas

- 125 pruebas automatizadas aprobadas en el entorno de desarrollo Linux,
  incluidas pruebas simuladas de interfaz y de distribución; resultado_315.txt.
- Importaciones de las bibliotecas requeridas verificadas en el entorno de
  desarrollo.
- Resolución y verificación de hash de las ruedas Windows para los tres
  intérpretes compatibles mediante pip download, sin ejecutarlas.
- Se conserva el esquema y el funcionamiento de los módulos de negocio.
- Se excluyen ejecutables propios, scripts PowerShell y BAT del ZIP.

## Comprobaciones pendientes antes de distribuir

- Análisis completo de los equipos afectados y revisión de la detección original
  por el proveedor de seguridad; confirmar si fue una amenaza real o falsa alarma.
- Analizar el ZIP y la carpeta extraída; detener la instalación si hay alertas.
- Instalar en Windows 11 desde un directorio limpio, con antivirus activo.
- Confirmar mensajes, barra de progreso, Finalizar, registro, red deshabilitada
  por defecto y arranque del servidor/cliente con TLS.
- Probar los nueve módulos con Administración y Gerencia, inicio de sesión,
  bloqueo, respaldo/restauración, reportes PDF y Excel y conexión entre dos equipos.
- Solo tras resolver la incidencia, considerar una distribución mediante un
  instalador estándar, firmado por el responsable del software y revisado.

No deben registrarse estas comprobaciones como aprobadas todavía. Las pruebas de
regresión funcional no son pruebas de ausencia de malware. La aplicación no debe
publicarse como verificada por Bitdefender antes de concluir la revisión.

Referencias oficiales:
- https://www.bitdefender.com/consumer/support/answer/2092/
- https://pip.pypa.io/en/stable/topics/secure-installs/
