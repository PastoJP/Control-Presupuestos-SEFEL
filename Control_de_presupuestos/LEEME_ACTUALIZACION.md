**Inicio actual:** use SEFEL.exe. Servidor, Cliente y Respaldos se abren en ventanas gráficas y regresan al menú al cerrar. Las instrucciones antiguas de consola son solo alternativas de diagnóstico. Consulte LEEME_PRIMERO.txt.

# SEFEL 3.1.6 — Inicio EXE

ACTUALIZACIÓN DEL MENÚ: abra SEFEL.exe para elegir Servidor, Cliente o Respaldos. Los archivos Servidor.exe y Abrir_SEFEL.exe son accesos directos que permanecen disponibles. Consulte LEEME_PRIMERO.txt.

**Lea primero LEEME_PRIMERO.txt.** El flujo local recomendado es
Instalar.bat una sola vez, Servidor.exe y Abrir_SEFEL.exe. La guía de
conexión avanzada de esta página se conserva para la red y los respaldos.

**Esta entrega contiene el código fuente completo y el instalador Instalar.bat.**
Lea LEEME_REVISION.txt junto a este archivo. No se ha verificado de manera independiente la resolución de las alertas anteriores de Advanced Threat Defense. No reutilice la instalación afectada, no desactive la protección,
no cree exclusiones ni restaure elementos en cuarentena para ejecutarlos.

## Cambios de esta revisión

- Servidor.exe y Abrir_SEFEL.exe reemplazan los dos BAT de inicio, manteniendo el mismo Python, argumentos y consola. Los binarios no tienen firma comercial; su ejecución real en Windows está pendiente de comprobación.

- El asistente confirma la instalación y ofrece únicamente Cerrar.
- Se retiraron servidor_panel.py y verificar_servicios.py, sin referencias de ejecución.
- Las nueve pantallas se preparan y dibujan detrás de la pantalla actual antes de sustituirla. Se conserva el menú superior por sesión.
- Se mantiene sin cambios el supervisor y el procedimiento de inicio local que ya funcionaba.

- Conexión directa mediante la misma verificación HTTPS y comprobación conjunta
  de los tres servicios. Se interrumpe la espera si finaliza el supervisor.
- Los módulos del servidor, sus permisos y los procesos de trabajo se conservan.

- Se comprueba la DACL (lista de control de acceso) de la carpeta privada
  antes de utilizar las claves. Una carpeta existente no equivale a permisos
  correctos. Si la verificación falla, se detiene la preparación.
- Si falla la preparación de una carpeta recién creada, solo se intenta
  retirar esa carpeta si está vacía. Nunca se borra una carpeta existente.
- La carpeta nueva recibe una DACL exacta mediante la API de Windows,
  que después se verifica leyendo su descriptor real.
- El supervisor directo registra la etapa de permisos antes de preparar
  la base central.
- Se recupera la apertura directa y visible en consola de la 3.1.2.
  Se mantiene el bloqueo contra instancias duplicadas.
- Se corrige el cierre de servicios aunque falle una tarea de mantenimiento.
- Se mantienen el servidor y los tres microservicios, HTTPS, roles, sesiones,
  cotizaciones, presupuestos, reportes, respaldos y datos de demostración.

## Instalación y apertura (una vez resuelta la alerta de seguridad)

1. Extraiga el ZIP completo en una carpeta nueva y permanente.
2. Tenga instalado Python oficial 3.12, 3.13 o 3.14 de 64 bits y conexión a Internet.
3. Abra Instalar.bat con doble clic. Aparecerá el asistente gráfico.
4. Pulse Instalar. La verificación de dependencias debe finalizar correctamente.
5. Al aparecer «SEFEL instalado correctamente», pulse Cerrar.
6. Abra Servidor.exe. Espere la confirmación de servicios y mantenga la consola abierta.
7. Abra Abrir_SEFEL.exe para iniciar sesión. Para cerrar el servidor pulse Ctrl+C en su consola.
   Para uso en red o respaldos, ejecute `.\Abrir_SEFEL.exe opciones` desde PowerShell en esta carpeta.
8. Si no termina, consulte instalacion.log o servidor_inicio.log. Si el antivirus genera otra
   alerta, detenga el ensayo y consulte al proveedor de seguridad.

Todo el proyecto, la documentación y el instalador están ahora en una sola
carpeta. El asistente no requiere ejecutar comandos manualmente y se
incluyen dos ejecutables nativos de inicio, sin scripts PowerShell ni archivos .iss. La
consola del BAT puede permanecer visible mientras el asistente está abierto.

Se debe probar el arranque en Windows 11 con el antivirus activo y sin
exclusiones, los permisos efectivos de la carpeta privada, la conexión TLS,
el inicio de sesión en dos equipos y la persistencia de los registros.
Recuperar el arranque anterior y cambiar el formato del instalador no
demuestra que la detección previa esté resuelta. Las pruebas de arranque no se realizaron en Windows.

## Datos de una instalación existente

Si ya utiliza la versión Instalacion_y_Navegacion sin problemas, siga ACTUALIZAR_SIN_REINSTALAR.txt. No hace falta reinstalar dependencias para aplicar únicamente los cambios de código de esta revisión.

La base central privada no se incluye. Proteja fuera del proyecto los datos
reales, respaldos verificados y claves. No elimine ni reemplace la carpeta
.sefel-private para intentar corregir un problema de permisos. Si se han
interrumpido los permisos, el propietario o responsable de seguridad debe
revisar la instalación y sus respaldos antes de usar nuevamente los datos.
No copie una .venv de una instalación señalada ni publique claves en GitHub.
