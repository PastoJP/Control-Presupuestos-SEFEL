# Revisión de detalles de uso y coherencia — SEFEL
Fecha: 17-12-2026.

## Objetivo

Conservar las funcionalidades de la versión anterior y corregir problemas
pequeños que podrían producir confusión, registros incorrectos o información
desactualizada. No se reemplaza la base real, el esquema de tablas, los roles,
el proceso de aprobación de cotizaciones ni la política de bloqueo de acceso.

## Correcciones realizadas

| Módulo | Problema detectado | Corrección |
|---|---|---|
| Gastos | Fecha fija de noviembre de 2026 al abrir o limpiar el formulario | Fecha local del día y etiqueta con formato DD-MM-AAAA |
| Gastos | La edición recuperaba el importe redondeado de una tabla | Se conserva el registro de datos sin redondear y se usa su ID |
| Gastos | Obras homónimas podían confundirse | Selector y registro asociados mediante identificador; código de obra visible |
| Gastos | El servidor aceptaba cero; el cliente no aceptaba coma decimal | Validación coherente en interfaz, API y operación de base, importe positivo y finito |
| Gastos | Guardado de un registro inexistente podía comunicar éxito | Comprobación de filas actualizadas y mensaje explícito |
| Obras | Por cada obra se consultaban sus dos montos por separado | Una sola consulta global para mostrar importes coherentes |
| Obras y Comparar costos | Búsqueda solo por nombre y pérdida de identidad de la selección | Código o nombre, tildes opcionales, selección por ID |
| Comparar costos | El filtro vacío podía mantener el detalle de una obra anterior | Limpieza del detalle y mensaje de ausencia de resultados |
| Recursos y Partidas | La búsqueda SQL interpretaba % y _ como comodines; no se mostraba una causa precisa en algunas validaciones | Búsqueda literal normalizada, nombre/código/unidad y otros campos del catálogo; foco en el primer campo obligatorio faltante y mensaje de error específico |
| Presupuestos y Gastos | Selectores sin nuevos registros hasta cambiar de módulo | Actualización periódica de catálogos conservando la selección por ID |
| Presupuestos | El costo vigente podía diferir del confirmado por el usuario | Se verifica el costo esperado dentro de la transacción antes de registrar el presupuesto |
| APU | Detalle y total se consultaban por separado | Total derivado de los mismos datos recuperados y selección preservada |
| Cotizaciones | Encabezado, detalle y totales podían corresponder a lecturas diferentes | Operación de consulta transaccional utilizada para detalle, exportación y presupuesto detallado |
| Asistente | No se admitía coma decimal en ciertos diálogos o no se avisaba cuando faltaba una selección | Entrada numérica compartida, mensajes concretos, selector desplazable y corrección sin perder datos anteriores |
| Sincronización | Una recarga inicial podía omitir cambios y una consulta fallida podía considerarse satisfactoria | Recarga inicial, reintento de resultados fallidos; se difiere una recarga mientras hay edición/modal y se evita mostrar avisos repetidos |
| General | Algunos montos de pantalla tenían separadores no chilenos o se redondeaban | Visualización con dos decimales y separadores chilenos en Obras, Gastos y Comparar costos |

## Archivos

Se incorporan las utilidades comentadas de sefel/presentacion.py y las pruebas
probar_detalles.py. Se han modificado vistas, operaciones de consulta y
validaciones de datos sin cambiar el esquema SQLite. Se mantiene la base sefel.db
original incluida en el ZIP anterior. El archivo servidor.db de producción
permanece en la instalación del usuario.

## Verificación técnica

Ejecutar Probar_SEFEL.bat después de Instalar.bat. Las pruebas automatizadas
utilizan copias y controles simulados; no alteran los datos reales.
El conjunto ejecutado consta de 62 pruebas, 55 satisfactorias y 7 omitidas
porque Django no está instalado en el entorno de revisión. Las 16 pruebas
nuevas pasaron. Consulte resultado_detalles_de_uso.txt.

## Verificación manual pendiente (Windows 11)

1. Iniciar servidor/cliente. Equivocarse en las credenciales tres veces:
   comprobar el contador, borrado de campos y bloqueo de 60 segundos.
2. Abrir Gastos y verificar la fecha actual. Registrar un monto decimal;
   editar únicamente el concepto y comprobar que no cambie el monto.
3. Crear dos obras de igual nombre y comprobar sus códigos.
   Buscar por código y sin tildes; comprobar el detalle de cada obra.
4. Buscar un recurso inexistente, regresar a la búsqueda original y comprobar
   que la lista vuelve a aparecer; verificar que % no devuelve todo el catálogo.
5. Abrir Presupuestos en un cliente y crear un APU desde otro equipo
   autorizado. Verificar que el selector se actualiza. Comprobar cantidades
   y precios antes de guardar el presupuesto.
6. Desconectar temporalmente el cliente durante una consulta. Verificar el
   estado de conexión y recuperación de la tabla, sin ventanas repetidas.
7. Crear una obra guiada e introducir cantidades como 2,5 y porcentajes
   como 12,5. Comprobar pantalla de revisión y cotización.
8. Exportar cotización y los cinco reportes; comparar sus montos. Verificar
   la copia y restauración con una base de prueba.
9. Ejecutar el conjunto de pruebas con Django instalado.

La revisión no certifica que la aplicación esté libre de defectos. Se mantiene
el requisito de no exponer la API local a Internet y la necesidad de validar
la aplicación en el entorno Windows de la empresa antes de usar datos reales.
