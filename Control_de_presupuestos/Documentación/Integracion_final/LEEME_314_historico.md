# SEFEL 3.1.4 — Navegación consistente y documentación

Se mantiene el alcance de Control de Presupuestos: Obras, Recursos, Partidas,
APU, Presupuestos, Gastos, Comparar costos, Cotizaciones y Reportes. Se
conserva el asistente visual y la base original `sefel.db`.

## Cómo actualizar SIN perder información

1. En el servidor actual, haga un respaldo con la herramienta anterior;
   compruebe que puede leerlo. Cierre todas las aplicaciones y detenga los servicios
   desde su ventana de servidor (o Ctrl+C en la versión anterior). Conserve una copia adicional de `servidor.db` fuera del proyecto.
2. Extraiga el ZIP. Copie el contenido de `Control_de_presupuestos` encima de su
   instalación actual. **No borre servidor.db, .git, .venv ni .sefel-private**.
   No elimine manualmente archivos auxiliares de SQLite.
3. Ejecute **Instalar_SEFEL.exe** en la primera instalación o actualización. Pulse Finalizar cuando la instalación verificada llegue al 100%.
   Python 3.12 o posterior, Windows 11 y acceso a internet para instalar dependencias.
4. Ejecute **SEFEL.exe** en el PC servidor. Seleccione su IPv4 y habilite la red
   local solo si necesita más computadores. Espere la comprobación de los tres servicios.
5. Use sus credenciales habituales. Administración y Gerencia ingresan únicamente
   con usuario y contraseña, sin cambiarla obligatoriamente ni introducir códigos.
   No se sobrescriben los hashes existentes. Las claves de demostración débiles
   (123) se conservan únicamente para uso local, en el PC servidor. Si necesita
   conexión desde otro computador, configure voluntariamente una clave segura
   una sola vez; después podrá conservarla.
6. Se mantiene una sesión por cuenta, bloqueo de 60 segundos al tercer
   fallo, vencimiento por inactividad a los 15 minutos y duración máxima de 8 horas.
   Si se cierra la aplicación sin conexión, el arrendamiento vence en hasta 120 s.

### Para conectar un segundo computador

- Instale esta misma versión en el segundo PC. No copie el archivo servidor.db.
- Copie **solo** el archivo `certificado_SEFEL.pem` generado por el servidor mediante
  un canal confiable, por ejemplo un pendrive. No copie .sefel-private al cliente.
- Abra `SEFEL_Cliente.exe`, indique la IPv4 del servidor y el certificado público.
- El servidor debe continuar ejecutándose. En Windows permita los puertos TCP 8000,
  8001 y 8002 únicamente en la red privada y para los equipos autorizados. No abra los
  servicios a Internet. Cambiar la IP requiere reiniciar el servidor y usar la nueva IP.
- La aplicación verifica el certificado y los tres servicios. No se desactiva TLS si
  la verificación falla. El certificado de confianza no se instala globalmente.

## Opciones nuevas de la aplicación

- Inicio: indicadores obtenidos de los datos del servidor (obras, cotizaciones
  pendientes y total presupuestado).
- Menú superior: Mi cuenta, Ayuda, versión, conexión y, únicamente para Administración,
  cuentas, registro de seguridad y respaldos.
- En Reportes: seleccione PDF o Excel antes de generar cualquiera de los cinco reportes.
- Búsquedas en obras, recursos, partidas, comparación y cotizaciones; filtro de estado
  en recursos, partidas y cotizaciones. En cotizaciones se puede buscar también fecha.
- Pulse el encabezado de una tabla para ordenar sus registros.
- Las advertencias de salida y los controles de campos complementan las validaciones
  del servidor. No vuelven automáticamente a enviar escrituras inciertas.

### Mejoras de interacción 3.1.1

- En el asistente, la creación de partidas y recursos reúne los datos en un solo formulario.
  Categoría y unidad admiten una selección habitual o texto personalizado.
- El selector de recursos y partidas existentes permite búsqueda por código y nombre.
- El editor APU del asistente permite editar consumos, ver el costo directo unitario
  y aplicar o descartar el borrador completo. Las eliminaciones requieren confirmación.
- Los formularios de recursos, partidas y cotizaciones validan y enfocan el primer campo
  con error antes de enviar al servidor; se conserva lo ingresado.
- Las cantidades aceptan coma o punto decimal sin agrupación. Los importes aceptan agrupación chilena (1.234,50) y no notación científica.
  Verifique el RUT, correo y teléfono del cliente si los completa.
- El servidor rechaza caracteres invisibles o de control, montos/cantidades inválidos
  y claves repetidas en solicitudes JSON.
- El inicio de sesión incluye la opción de mostrar contraseña; ante fallo vuelve a
  ocultarla, vacía ambos campos y conserva el contador de intentos.

### Correcciones de estabilidad 3.1.2

- La revisión automática identifica la captura de teclado/ratón directamente en
  Tcl/Tk: una lista desplegable interna no se confunde con una ventana Python.
  Se aplaza la recarga mientras haya una selección o formulario abierto.
- Si una actualización automática falla, queda pendiente y se reintenta sin
  interrumpir la captura. El registro conserva el tipo del error.
- Reportes: importación y guardado controlados; mensajes útiles si falta una
  dependencia, la extensión es incorrecta o el archivo está abierto.
- Se elimina el cambio obligatorio de contraseña; el cambio voluntario y la
  recuperación por Administración siguen disponibles sin caducidad de clave.

## Respaldos

Desde Administración > Respaldos se puede activar un respaldo automático
(programado cada 24 horas inicialmente), modificar el intervalo, consultar el último
respaldo verificado o generar uno manualmente. La tarea se ejecuta mientras el
servidor está iniciado. Los archivos .sefel se guardan en la carpeta de respaldos del
servidor (carpeta personal de Windows, Respaldos_SEFEL/instalacion-…) y se cifran de forma autenticada; no son bases SQLite para abrir directamente.

Conserve una copia **externa y protegida** de los archivos .sefel y de la carpeta
.sefel-private por separado, con acceso exclusivo a la persona responsable.
La clave `respaldo.key` es imprescindible para recuperar los respaldos cifrados.
Conserve la carpeta privada completa para conservar la identidad del servidor y las copias.
No suba esas claves ni los datos privados a GitHub. No borre la identidad del
servidor ni regenere sus claves si se pierden; recupérelas desde la copia protegida.

Para restaurar: cierre los clientes, detenga los servicios, ejecute
Respaldos_SEFEL.exe en el servidor y seleccione la copia. La herramienta verifica
la integridad y conserva una copia previa de la base activa. Las sesiones antiguas
se invalidan. No se elimina el respaldo previo automáticamente.

Para recuperación de la cuenta: con el servidor detenido, use
Recuperar_Clave.exe en el equipo servidor. La cuenta conserva su rol y se revocan sus sesiones.

## Pruebas

Ejecute `Verificar_SEFEL.exe`; utiliza bases temporales y no altera la base central.
Consulte Documentación/Integracion_final/10_revision_313.md y resultado_313.txt
para el alcance, las pruebas automatizadas y las comprobaciones manuales pendientes.

En Windows 11, abra varias listas desplegables durante más de cinco segundos;
cambie entre Obras, Recursos, APU y Reportes; exporte cada reporte en ambos formatos.
Cierre sesión e ingrese varias veces con la misma contraseña. Si aparece otro aviso
inesperado, entre a `%USERPROFILE%\SEFEL\Registros\aplicacion.log` para obtener
la última línea y reportarla, sin compartir contraseñas ni datos de clientes.

No se garantiza ausencia total de defectos ni protección frente a un administrador
del sistema operativo comprometido. Las pruebas automatizadas no sustituyen las
pruebas gráficas ni la conectividad entre dos equipos Windows 11.

## Novedades de 3.1.3

- Se entregan seis lanzadores nativos Windows x64 sin archivos .bat. **No son un
  empaquetado autónomo del intérprete**: mantenga los archivos Python junto a los
  ejecutables y disponga de Python 3.12 o posterior de 64 bits. El instalador crea
  o reutiliza el entorno privado .venv, comprueba dependencias y crea accesos.
- Instalar > progreso real por etapas > Finalizar. Puede abrir SEFEL al finalizar.
  Si falla, revise instalacion.log y vuelva a intentar. Los exe no tienen firma
  digital y pueden aparecer advertencias de reputación de Windows.
- SEFEL.exe abre el selector del servidor; la ventana del servidor debe permanecer
  abierta mientras otros equipos usen la aplicación. El botón Detener servidor
  solicita un cierre ordenado. SEFEL_Cliente.exe conecta al servidor ya iniciado.
- Gastos: permite elegir una partida presupuestada, agregar un concepto adicional
  con confirmación, revisar fecha en calendario, comparar por identificador y
  detectar ediciones concurrentes. Se migran los registros antiguos sin borrarlos.
- RUT, correo, teléfono, nombres, fecha, importes, totales y códigos más estrictos.
  Los reintentos de alta de obra, gasto y asistente tienen comprobante atómico.
- Se conserva la contraseña existente, la sesión única y el bloqueo de 60 segundos.
- Se incluyen 120 criterios clasificados, no 120 correcciones confirmadas: algunos
  requerían pruebas Windows o funcionalidades adicionales. Revise la matriz.
- Actualización sobre una carpeta anterior: tras verificar la versión nueva, puede
  retirar los .bat anteriores (solo esos lanzadores); deje intactos .git, .venv,
  servidor.db, sefel.db y .sefel-private.


## Actualización 3.1.4 — menú lateral común

Las nueve vistas comparten el catálogo de navegación de sefel/navegacion.py.
Cotizaciones permanece accesible desde todos los módulos. La opción activa se
resalta y se mantiene el cierre de sesión. Se retiran botones duplicados.
No hay cambios de esquema o contraseñas en esta actualización.

Consulte GUIA_REEMPLAZO_GITHUB.md, Documentación/GUIA_CODIGO_SEFEL.md
y Documentación/Integracion_final/11_navegacion_314.md para el reemplazo, los
archivos de código y las pruebas. El resultado automatizado se guarda en
Documentación/Integracion_final/resultado_314.txt. La prueba de escritorio
Windows y el acceso de dos equipos todavía deben verificarse.
