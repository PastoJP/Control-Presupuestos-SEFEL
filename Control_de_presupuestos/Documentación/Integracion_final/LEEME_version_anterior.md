# SEFEL — Actualización de estabilidad y recuperación

Esta actualización parte de la versión entregada al 100% (commit 04). Conserva
los módulos, el flujo guiado, la interfaz general, los roles, las dependencias
y la base original de demostración. No reemplaza las obras, los presupuestos
ni las cotizaciones de producción.

## Actualizar sin perder información (Windows 11)

1. En el PC servidor, haga una copia de seguridad con `Respaldos_SEFEL.bat`
   (opción 1) de la instalación que utiliza actualmente.
2. Cierre todas las aplicaciones SEFEL y detenga los tres servicios con Ctrl+C
   en la ventana del servidor. Espere a que finalicen.
3. Guarde una copia adicional de su archivo `servidor.db` fuera del proyecto.
   Si existen archivos `servidor.db-wal`, `servidor.db-shm` o
   `servidor.db-journal`, no los elimine manualmente; compruebe que los
   servicios se hayan detenido correctamente.
4. Descomprima este ZIP y copie **el contenido** de la carpeta
   `Control_de_presupuestos` sobre la carpeta actual, reemplazando los archivos
   de código. Conserve el archivo **servidor.db**, la carpeta `.git` del
   repositorio y, si funciona, el entorno `.venv`. No elimine la carpeta
   original antes de conservar estos datos.
5. Si es una instalación nueva, ejecute `Instalar.bat`. Si mantiene su
   entorno virtual anterior, no es obligatorio reinstalar.
6. Ejecute `Abrir_SEFEL.bat` en el servidor y `Abrir_Cliente.bat` en los demás
   PCs de la misma red. Actualice tanto servidor como clientes.

**Importante:** el ZIP incluye la base original `sefel.db` del archivo
entregado, idéntica byte por byte. No incluye la base central `servidor.db`
con los datos reales que usted haya registrado. No se debe copiar la base
central a cada cliente ni usar GitHub como respaldo de datos privados.

## Respaldos y restauración (prueba CP-017)

- Crear un respaldo: abra `Respaldos_SEFEL.bat`, opción 1.
- Consultar el estado de la base central: opción 3.
- Restaurar: cierre todas las ventanas de la app, detenga el servidor,
  elija la opción 2, seleccione el respaldo y escriba RESTAURAR.
- El sistema crea una copia previa de la base actual, verifica la copia a
  restaurar y solo entonces realiza el reemplazo. Las sesiones de acceso
  restauradas se invalidan. Si la base actual está dañada, sus bytes se
  conservan aparte como archivo .danada (no como respaldo válido).
- Los archivos se almacenan en la carpeta Respaldos_SEFEL del usuario de
  Windows. No deben añadirse a GitHub.
- Si existe el archivo restauracion_temporal.db de la versión anterior, el
  nuevo procedimiento no lo utiliza ni lo sobrescribe.

## Qué se mejoró

- Conexiones SQLite cerradas y transacciones revertidas ante errores.
- Respaldo consistente, verificación de integridad, restauración con archivo
  temporal único, copia previa y bloqueo de restauración si un servicio sigue
  activo. No se eliminan archivos auxiliares de transacciones.
- Inicio supervisado de los tres servicios y preparación inicial en una copia
  temporal, publicada solo después de completar la migración y la carga.
- Bloqueo de acceso de 60 segundos mantenido por el servidor. Temporizador
  visual único; se borran ambos campos cuando falla el acceso.
- Sesiones vencidas/revocadas diferenciadas de errores de conexión.
  Se mantiene la sesión al consultar reportes, y el título de la ventana
  se limpia al recuperar la conexión.
- Código de recurso y partida inalterable por las operaciones de edición API.
  No cambia el formato de identificadores ni las relaciones anteriores.
- Validación más precisa, rechazo de valores no finitos y límites de campos.
- Asistente con botones legibles, validación anticipada, advertencia al
  cancelar y protección contra doble clic durante el guardado.
- Exportaciones PDF temporales para conservar el archivo anterior si falla
  una exportación. No se modifica el diseño de los PDF.
- Registro de errores inesperados del cliente sin contraseñas, tokens ni
  contenidos del formulario, en SEFEL/Registros dentro del perfil del usuario.
- Herramienta **Cambiar_Clave_SEFEL.bat** para cambiar contraseñas en el PC
  servidor con los servicios detenidos. Revoca sesiones de esa cuenta.
  No se cambian automáticamente las credenciales existentes.

## Pruebas

Ejecute `Probar_SEFEL.bat` en Windows 11 después de Instalar.bat. Se ejecutan
las pruebas anteriores y nuevas sobre copias temporales; no requieren que
el servidor esté iniciado ni alteran la base real.

Se incluye el resultado de revisión técnica en Documentación/Integracion_final.
La prueba manual de restauración en Windows 11, la interfaz visual, la
conexión entre dos PCs y las pruebas con las dependencias exactas siguen
pendientes de verificar en el entorno final. No se declara CP-017 aprobada
en el informe académico hasta repetirla allí.

## Límites antes de usar el sistema con datos reales

La versión conserva el servidor de desarrollo Django y la comunicación HTTP
local. No está preparada para exponer los puertos a Internet: para producción
hace falta un despliegue con servidor WSGI, HTTPS, gestión de secretos,
permisos del sistema operativo y copias fuera del equipo servidor. Las
contraseñas iniciales de demostración deben rotarse. La autenticación
multifactor y una auditoría de seguridad completa no forman parte de esta
actualización. Los respaldos contienen información sensible: deben almacenarse
en una ubicación privada y protegida.

## Ajuste posterior: contador de acceso

La pantalla de inicio de sesión informa el intento efectivo de 3 y cuántos
quedan. Al tercer fallo muestra «Intento 3 de 3» junto a la cuenta regresiva
de 60 segundos. El contador proviene del servidor y corresponde al límite más
cercano entre la cuenta y el origen de la conexión; no se reinicia al cerrar
la aplicación ni cambiar de usuario desde el mismo origen. Tras un ingreso
correcto se eliminan los intentos de la cuenta y origen correspondientes.

Para aplicar este ajuste es necesario actualizar servidor y cliente y reiniciar
los servicios. No requiere migraciones adicionales ni reemplazar servidor.db.
La revisión técnica ejecutó 46 pruebas: 39 satisfactorias y 7 omitidas por
ausencia de Django. Se incluye una comprobación simulada de la pantalla
y su temporizador. Pendiente comprobar visualmente en Windows 11.

## Ajuste de detalles de uso y coherencia de datos

Esta versión acumula las correcciones de estabilidad, respaldo y contador de
acceso anteriores. No modifica el diseño general ni elimina ningún módulo.

- Gastos: fecha actual por defecto, monto original al editar, selección de obra
  por código, validación de importes y mensajes que conservan el formulario.
- Obras y Comparar costos: búsqueda por nombre/código sin distinguir tildes,
  identificación de obras homónimas, importes con decimales y formato chileno.
- Recursos y Partidas: búsqueda literal por los campos del catálogo,
  indicación cuando no hay resultados, foco en el campo obligatorio faltante
  y preservación de la selección al actualizar.
- Presupuestos: los selectores de obras y APU se actualizan sin perder la
  selección; el servidor rechaza un costo unitario que cambió después de
  confirmarlo. Se conserva el precio histórico una vez guardado.
- APU y Cotizaciones: detalle y totales coherentes, obtención de los datos de
  PDF de cotización mediante una lectura consistente, limpieza de detalles
  ajenos y preservación de la selección.
- Asistente: acepta coma decimal, permite corregir el valor sin perder lo
  escrito, conserva cantidades al editar y explica las selecciones faltantes.
- Sincronización: primera actualización aun con la misma revisión, reintento
  de consultas fallidas y menos avisos repetidos; no se sobrescriben formularios
  en edición. El título indica cuando falta una actualización.

No hay migraciones nuevas. Es necesario actualizar tanto el servidor
como los clientes porque se incorpora una operación de lectura en la API y
se devuelven identificadores adicionales en Gastos.

Pruebas automatizadas: 62 ejecutadas, 55 satisfactorias y 7 omitidas por
ausencia de Django en el entorno de revisión. Incluyen 16 pruebas nuevas.
Consulte Documentación/Integracion_final/07_detalles_de_uso.md.
La comprobación visual y las pruebas HTTP completas deben ejecutarse en Windows.
