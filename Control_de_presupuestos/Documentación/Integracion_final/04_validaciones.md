# Hito 04 — Validaciones e integración final (100 %)

## Objetivo
Integrar las reglas de entrada de la versión final acordada sobre el hito 03, conservando los comentarios y documentación acumulados.

## Cambios y justificación
- Centralización de reglas de texto, números finitos, identificadores, fechas y datos de contacto en `sefel/validaciones.py`.
- Validación de argumentos en la API antes de ejecutar operaciones autorizadas; errores de entrada diferenciados.
- Validación del proyecto guiado, incluyendo cantidades, recursos repetidos y antecedentes. Se conserva el guardado transaccional y la reversión ante errores.
- Refuerzo de formularios del asistente sin cambiar su diseño claro.
- Se mantienen autenticación, limpieza de ambos campos del login, identificadores y restricciones previas.

## Archivos
- `sefel/validaciones.py` (nuevo)
- `sefel/proyecto_guiado.py`, `sefel/asistente_view.py`, `servidor/views.py` (actualizados)
- `probar_validaciones.py`, `VALIDACIONES_LEEME.txt` (nuevos)
- Este documento y `resultado_hito_04.txt` (evidencia).

## Pruebas ejecutadas
En Python 3.13, sobre copias temporales de la base de datos: 8/8 pruebas de validaciones, 3/3 pruebas de regresión del asistente y seguridad (algunas se repiten por herencia), comprobación de migraciones, códigos, categorías e integridad satisfactoria. Sintaxis Python correcta. Consultar salida real adjunta. Se observaron advertencias ResourceWarning por conexiones SQLite no cerradas explícitamente.

## Limitaciones y decisiones
100 % significa integración de los cuatro hitos, no certificación de seguridad. Los límites numéricos son provisionales. Pendientes: pruebas Windows y HTTP real, mensajes inline en todos los formularios, advertencias de nombres duplicados, idempotencia, Decimal integral y nuevas restricciones SQL. Se conserva la base del hito 03 y se trasladan los archivos funcionales de validación de la versión final, no se reemplazan los demás archivos por variantes sin los comentarios previos. No se incluye servidor.db ni entorno virtual. Respaldar datos antes de reemplazar la carpeta.
