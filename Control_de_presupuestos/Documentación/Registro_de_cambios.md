## Versión 1.1 - Mejoras de seguridad en inicio de sesión

**Cambios realizados para la versión 1.1:**

- Se eliminó el mensaje de confirmación mostrado después de un inicio de sesión correcto.
- Se agregó validación del usuario ingresado.
- Se agregó validación de la contraseña.
- Se rechazó el acceso cuando las credenciales son incorrectas.
- Se mantuvo la validación de campos vacíos.
- Se mejoraron los mensajes mostrados cuando las credenciales son incorrectas.

**Casos de prueba relacionados:**

- CP-001 - Inicio de sesión con credenciales válidas.
- CP-002 - Inicio de sesión con usuario inexistente.
- CP-003 - Inicio de sesión con contraseña incorrecta.
- CP-004 - Inicio de sesión con campos vacíos.

**Estado:**  
Finalizado.

**Resultado obtenido:**  
La versión 1.1 corrigió los defectos encontrados inicialmente en el módulo de inicio de sesión. Después de realizar las correcciones, se repitieron las pruebas y el sistema rechazó correctamente usuarios inexistentes, contraseñas incorrectas y campos vacíos, permitiendo el acceso únicamente con credenciales válidas.

**Mejoras pendientes para versiones posteriores:**  
El bloqueo temporal después de tres intentos fallidos consecutivos se deja pendiente para una versión futura del sistema.

## Versión 1.2 - Correcciones posteriores a las pruebas

**Versión anterior:** v1.1

**Nueva versión:** v1.2

**Tipo de cambio:**  
Corrección de defectos y mejoras funcionales.

**Cambios realizados:**

- Se corrigió DEF-006 agregando validación de formato y validez de fechas en el módulo de gastos.
- El sistema ahora exige fechas con formato `DD-MM-AAAA`.
- Se impide registrar fechas inexistentes, como `31-02-2026`.
- Se impide registrar fechas sin el formato establecido, como `01012006`.
- Se mantiene el registro normal de fechas válidas.

**Verificación de la corrección:**

Se repitió el caso de prueba relacionado después de modificar el código.

Resultados:

- `01012006` → rechazado correctamente.
- `31-02-2026` → rechazado correctamente.
- `18-11-2026` → aceptado correctamente.

**Resultado de la verificación:**  
Aprobado.

**Defectos corregidos hasta el momento:**

- DEF-006 - El sistema acepta fechas con formato inválido en gastos.

**Estado:**  
Finalizado.

## Versión 1.3 - Correcciones funcionales

**Versión anterior:** v1.2

**Nueva versión:** v1.3

**Tipo de cambio:**  
Corrección de defectos funcionales detectados durante las pruebas del sistema.

**Cambios realizados:**

-Se corrigió DEF-009, implementando correctamente la opción Cerrar sesión.
-Al cerrar sesión, la pantalla actual se limpia y el sistema vuelve al inicio de sesión.
-Se corrigió DEF-010, implementando el filtrado de obras mediante el campo Buscar obra.
-El buscador permite encontrar obras utilizando nombres completos o parciales.
-Al dejar vacío el campo de búsqueda, se vuelven a mostrar todas las obras.
-Se corrigió DEF-011, permitiendo acceder a la comparación de costos desde una obra seleccionada.
-Al hacer doble clic sobre una obra, el sistema abre el módulo de comparación de costos y selecciona automáticamente la obra consultada.

**Casos de prueba relacionados:**

-CP-018 - Cerrar sesión correctamente.
-CP-019 - Buscar una obra registrada.
-CP-020 - Acceder a los costos desde una obra.

**Verificación de la corrección:**

-La opción Cerrar sesión devuelve correctamente al usuario a la pantalla de inicio de sesión.
-El buscador filtra correctamente las obras mientras se escribe.
-La opción de consulta de costos permite abrir el módulo de comparación desde una obra seleccionada.

**Defectos corregidos hasta el momento:**

-DEF-009 - La opción Cerrar sesión no funciona.
-DEF-010 - El buscador de obras no filtra los resultados.
-DEF-011 - La opción Ver costos no funciona.

**Estado:**  
Finalizado.

## Versión 1.4 - Correcciones finales y mejoras de validación

**Versión anterior:** v1.3

**Nueva versión:** v1.4

**Tipo de cambio:**
Corrección de defectos y mejoras de validación y usabilidad.

**Cambios realizados:**

- Se corrigió DEF-008, agregando una comprobación de existencia de la base de datos antes de iniciar el sistema.
- Se evita la creación silenciosa de una nueva base de datos cuando sefel.db no está disponible.
- Se corrigió DEF-004, mejorando los mensajes de validación de montos en Presupuestos.
- Se corrigió DEF-005, mejorando los mensajes de validación de montos en Gastos.
- Se corrigió DEF-007, incorporando búsqueda de obras en la comparación de costos.
- Se mantuvieron las correcciones realizadas en versiones anteriores.

**Casos de prueba relacionados:**

- CP-008
- CP-009
- CP-010
- CP-012
- CP-013
- CP-015
- CP-017

**Estado:**
Finalizado.
## Actualización de estabilidad y recuperación (posterior al commit 04)

- Corrección del cierre de conexiones SQLite y del reemplazo de respaldo.
- Copia previa, cancelación segura y bloqueo de restauración mientras el servidor está activo.
- Mejoras de validación, sesiones, sincronización, códigos, asistente y exportaciones PDF.
- Nuevas pruebas de regresión y herramienta local de cambio de contraseña.
- Se conserva el alcance, los datos originales y el flujo de trabajo anterior.

Estado: correcciones implementadas y pruebas automatizadas ejecutadas en
copias temporales; confirmación manual en Windows 11 pendiente.
Ver Integracion_final/05_estabilidad_y_recuperacion.md.

## Ajuste de contador de intentos de acceso
- Se muestra «Intento 1 de 3. Quedan 2 intentos» y «Intento 2 de 3. Queda 1 intento».
- Durante el bloqueo se mantiene «Intento 3 de 3» con el tiempo restante.
- El valor se recibe desde el servidor; se conserva la política de bloqueo y se mantiene la base de datos.
- Se incorporan pruebas de contador, persistencia, reinicio y comunicación.

## Ajuste de detalles de uso y coherencia de datos

- Se corrigió la fecha fija del formulario de Gastos y la pérdida de precisión
  al editar montos. Se usan identificadores únicos para seleccionar obras.
- Se mejoraron búsquedas, estados vacíos, recuperación ante fallos de consulta
  y conservación de selecciones.
- Se comprobaron costos de APU dentro de la transacción de guardado del
  presupuesto y se unificó la consulta de cotización para pantalla y PDF.
- Se mejoró la sincronización de catálogos y la entrada decimal del asistente.
- Se agregaron 16 pruebas automatizadas de regresión sobre copias temporales.

Estado: implementado, 55 pruebas satisfactorias de 62; 7 omitidas por
no disponer de Django. Validación visual y conectividad real entre equipos
pendientes en Windows 11. Ver Integracion_final/07_detalles_de_uso.md.

## 3.1.0 — Entrega profesional
- Inicio asistido, accesos de Windows, panel de datos, ayuda y opciones de cuenta.
- MFA administrativo, contraseña inicial, bloqueo y expiración de sesión, TLS,
  autorización de administración, claves de instalación y bitácora.
- Respaldos cifrados verificables y programación configurable, índices y revisión.
- Exportación de cinco reportes en Excel, búsqueda/filtros, ordenación, controles
  visuales y confirmación de formularios.
- Pruebas automatizadas nuevas y plan de aceptación Windows (pendiente de ejecución).
  No se reemplaza la base de producción ni se elimina funcionalidad previa.


## 3.1.1 — Acceso simplificado y validación reforzada
- Por solicitud del usuario, se retira MFA/TOTP tanto de la interfaz como del servidor.
  La migración limpia los secretos antiguos en la BD y revoca las sesiones previas una vez.
  Conserva hashes, cuentas, roles, contraseñas temporales, bloqueo y sesión única.
- Mostrar/ocultar contraseña, creación agrupada de partidas y recursos, búsqueda de
  catálogo, edición de consumos, costo directo visible y borrador de APU con cancelar/aplicar.
- Validación previa a guardar con foco en el campo, controles de texto normalizado y
  rechazo de valores numéricos ambiguos y claves JSON duplicadas. Conserva módulos y datos.
- Suite actualizada de 86 pruebas automatizadas. Aceptación visual y multi-PC Windows pendiente.


## 3.1.2 — Estabilidad transversal y contraseña permanente

- Corrección de captura de ventanas nativas Tcl/Tk: los selectores ya no intentan
  resolver una ventana emergente sin objeto Python. La revisión automática se
  aplaza y se reanuda sin cerrar el formulario; errores de recarga se registran y reintentan.
- Exportación PDF/Excel con manejo de dependencias, permisos y destino.
- Migración de contraseñas sin reemplazar hash ni salt: se elimina la obligación
  inicial en cuentas existentes, nuevas y restablecidas. Las credenciales débiles
  de demostración siguen restringidas al PC servidor.
- Se conserva bloqueo de 60 s, contador de intentos, sesión única y permisos.
- Se añade probar_interfaz_312.py y se actualizan las pruebas de acceso.
