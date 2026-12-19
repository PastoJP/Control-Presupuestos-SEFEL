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


## Versión 3.1.3 — Revisión de calidad e instalación

- Lanzadores Windows x64, instalador verificable con Finalizar y panel de servidor.
- Validaciones de entrada y cantidades, vínculo gastos/partidas, comprobantes de reintentos, revisión concurrente, auditoría, exportación y controles de interfaz.
- Migraciones aditivas, sin reemplazar credenciales ni la base central.
- Matriz de 120 criterios y resultado automatizado en Integracion_final/10_revision_313.md y resultado_313.txt.
- Pendiente la comprobación gráfica en Windows 11 y conectividad entre dos equipos.


## Versión 3.1.4 — Corrección de navegación, comentarios y documentación

- Se unifica el menú lateral mediante sefel/navegacion.py.
- Las nueve secciones son visibles desde cualquier módulo autenticado; se elimina navegación duplicada.
- Se conservan identidad, rol, sesión, operaciones y datos anteriores.
- Se agregan 114 docstrings, guía por componente, guía GitHub y siete pruebas de regresión.
- No hay cambios de esquema ni de formato de base. Verificar en Windows 11 antes de entregar.

## Versión 3.1.5 — Revisión de distribución

- Retiro de instaladores y arrancadores propios señalados por Bitdefender; se
  elimina también la creación automática de accesos directos por PowerShell.
- Preparación explícita de entorno Python, paquetes fijados con hashes, registro
  de instalación y comprobación de dependencias.
- La red se habilita únicamente por decisión explícita del responsable.
- Nuevas pruebas de distribución y documentación de la incidencia, sin cambiar
  la base de datos ni los módulos de negocio.
- Estado: candidata de revisión; no confirmada por Bitdefender.

## Versión 3.1.6 — Proyecto de instalación convencional

- Se conserva la interfaz gráfica original, se añade porcentaje visible y salida
  de éxito únicamente tras pasar verificaciones.
- Proyecto Inno Setup para generar Instalar_SEFEL.exe en Windows sin reutilizar
  binarios retirados ni usar PowerShell.
- Accesos normales al servidor, cliente y respaldos; escritorio opcional.
- No cambia el esquema ni los módulos del negocio. 132 pruebas automatizadas.
- Compilación, firma y verificación en Windows/Bitdefender pendientes.

### Variante de distribución: 3.1.6 con instalador original

- Se conserva el ejecutable original 3.1.3 exacto, ubicado fuera de la carpeta
  funcional. El nuevo punto de entrada carga la interfaz y preparación 3.1.6.
- Tras una preparación correcta, el mismo ejecutable ofrece Servidor, Cliente
  y Respaldos. No se reemplaza la aplicación con 3.1.3.
- Se mantienen el esquema, datos de demostración, módulos y comprobaciones
  de seguridad de la aplicación. Se agregan diez pruebas del puente.
- El ejecutable original tiene una detección anterior sin esclarecer. Se
  requiere revisión de Bitdefender y validación real en Windows 11.


## 3.1.6 — Limpieza y apertura al finalizar
- Retiro del proyecto Inno Setup y de su guía de compilación.
- Casilla opcional «Abrir SEFEL al finalizar», disponible tras el éxito,
  desmarcada inicialmente. Finalizar abre el selector solamente si se marca.
- Se conserva el ejecutable original, los módulos de negocio y la base.
- 145 pruebas automatizadas aprobadas. Prueba Windows y revisión de la
  detección Bitdefender aún pendientes.


## 3.1.6 — Candidata de revisión de arranque
- Corrección de comprobación de permisos privados y rechazo seguro de
  carpetas existentes sin permisos válidos.
- Diagnóstico de etapas, límite de espera, panel único y cierre de servicios.
- Pruebas simuladas nuevas; se conserva el código y la base de demostración.
- Se retira el ejecutable señalado de esta entrega de revisión. Pendiente
  veredicto Bitdefender, pruebas NTFS y distribución Windows validada.


## 3.1.6 — Variante de instalación BAT (19/12/2026)

- Instalar.bat vuelve a ser la entrada de doble clic; conserva asistente, apertura opcional y selector.
- Se integra inicio_sefel.py en la carpeta funcional. Se conservan las reglas de negocio y el arranque revisado.
- No incluye binarios propios, ISS ni PowerShell. La detección previa sigue pendiente de revisión y las pruebas reales de Windows siguen pendientes.


## 3.1.6 — Arranque directo de servidor (19/12/2026)

- Se recupera el flujo de inicio directo en consola de la 3.1.2, conservando el asistente gráfico y el selector de 3.1.6.
- El supervisor comprueba los permisos privados antes de la base y registra las etapas. Los tres servicios y la validación HTTPS se conservan.
- La detección de Bitdefender sigue pendiente de resolución.

## 3.1.6 — Instalación y navegación (19/12/2026)
- Confirmación de instalación con único botón Cerrar; no hay autoapertura.
- Se conserva el arranque local de Inicio_Simple.
- Se retiran dos scripts antiguos de inicio sin uso operativo.
- Transición compartida de los nueve módulos; la pantalla anterior permanece
  mientras se prepara y dibuja la siguiente.
- Menú superior persistente por sesión y sincronización vinculada a la pantalla.
- Consulte Integracion_final/22_instalacion_y_transicion.md.

## 3.1.6 — Inicio EXE (19/12/2026)
- Servidor.exe y Abrir_SEFEL.exe sustituyen las dos entradas BAT de inicio.
- Mantienen el mismo intérprete, los mismos argumentos y una consola visible.
- Se conserva Instalar.bat y el asistente con confirmación y cierre único.
- No se modifica el supervisor, la base de datos, el login, los permisos,
  las dependencias ni la navegación.
- Código fuente y compilación en herramientas/COMPILAR.md.
- No hay firma de código comercial; prueba de ejecución en Windows pendiente.

## 3.1.6 — Selector gráfico previo al inicio (19/12/2026)
- SEFEL.exe abre un menú con Servidor, Cliente y Respaldos antes del login.
- Servidor verifica disponibilidad; inicia los servicios solo si no hay
  conexión local verificada ni puertos ocupados, y abre el login al verificar.
- Se conserva el acceso de red existente mediante una acción explícita.
- Los dos ejecutables anteriores son idénticos, igual que servidor, vistas,
  sesiones, permisos, base, dependencias, cifrado y recuperación.

## 19/12/2026 — Inicio gráfico y retorno al menú
- El menú espera el cierre de cada ventana y vuelve a mostrarse.
- Cliente y Servidor utilizan el intérprete gráfico del entorno instalado.
- El supervisor sigue utilizando los mismos bloqueos, TLS, migraciones y
  servicios. Si fue iniciado por el menú, recibe una orden de cierre propia;
  no se detienen servidores preexistentes ni procesos ajenos.
- Los respaldos tienen ventana gráfica y reutilizan las operaciones existentes,
  con confirmación de restauración y de respaldo sin cifrar.
- Se distingue una base central aún no inicializada de una base dañada.
- Se mantienen los accesos directos anteriores como diagnóstico y se guardan
  las salidas de los procesos gráficos en registros locales.
- No se modifican credenciales, permisos del antivirus, datos reales ni
  dependencias. La verificación visual y real en Windows queda pendiente.
