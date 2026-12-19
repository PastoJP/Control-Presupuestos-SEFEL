**Inicio actual:** use SEFEL.exe. Servidor, Cliente y Respaldos se abren en ventanas gráficas y regresan al menú al cerrar. Las instrucciones antiguas de consola son solo alternativas de diagnóstico. Consulte LEEME_PRIMERO.txt.

# Guía de código SEFEL 3.1.6

ACTUALIZACIÓN DEL MENÚ: abra SEFEL.exe para elegir Servidor, Cliente o Respaldos. Los archivos Servidor.exe y Abrir_SEFEL.exe son accesos directos que permanecen disponibles. Consulte LEEME_PRIMERO.txt.

**Revisión del arranque e instalador BAT:** se mantiene la verificación
de DACL, el registro de etapas y el bloqueo del supervisor. El acceso gráfico
se inicia con Instalar.bat, que llama a inicio_sefel.py. No se incluyen
los antiguos ejecutables señalados. Los dos EXE actuales se compilaron desde herramientas/inicio_windows.c. Consulte Integracion_final/17_instalador_bat.md.
Las referencias a las entregas anteriores son históricas.

Esta guía permite localizar la lógica del sistema, explicar los archivos durante una
defensa académica y mantener el proyecto sin modificar componentes que no corresponde.
El código incluye comentarios explicando los bloques y docstrings para funciones
importantes. Los documentos de Integracion_final y los registros históricos conservan
los detalles de las entregas anteriores.

## Arquitectura y flujo de información

```
 Instalar.bat                       Python del entorno local
       |                              |
 inicio_sefel.py                   lanzador.py
       |
 instalador.py
                                      |
                             app.py -> LoginView
                                      |
                          vistas Tkinter y navegación
                                      |
                              sefel/cliente_api.py
                                      |
                       HTTPS -> Django (3 servicios)
                     autenticación / catálogo / gestión
                                      |
                        validaciones y lógica de negocio
                                      |
                             SQLite (servidor.db)
```

El cliente no necesita abrir la base central directamente. Realiza consultas por
la API al servidor; el servidor aplica las reglas y modifica la base. Los dos
roles comparten navegación, pero la autorización de escritura es del servidor.
No se necesita una base diferente por usuario.

## Ejecución, instalación y mantenimiento

Esta variante de 3.1.6 conserva el asistente gráfico que se abre con
Instalar.bat. Tras verificar las dependencias y guardar la confirmación,
muestra únicamente Cerrar. No inicia procesos adicionales.
Para uso habitual, abra SEFEL.exe y elija una opción. Los accesos directos en consola se conservan para diagnóstico.
Validación visual de Windows pendiente.

| Archivo | Responsabilidad |
|---|---|
| inicio_menu.py | Menú persistente; sigue el proceso seleccionado y reaparece tras el cierre. |
| procesos_gui.py | Abre procesos con Python gráfico y registra su salida. |
| inicio_modo_gui.py | Despacha cada modo gráfico. |
| sesion_gui.py | Configuración HTTPS, conexión, apertura del cliente y cierre del supervisor propio. |
| respaldos_gui.py | Ventana de respaldo, restauración e integridad; llama a la lógica existente. |
| app.py | Punto de inicio de Tkinter, registro de fallos, cierre y pantalla de acceso. |
| Instalar.bat | Acceso de doble clic, localiza la carpeta del proyecto e invoca Python oficial. |
| inicio_sefel.py | Coordina el asistente, comprueba la preparación y muestra el selector solo por petición explícita. |
| instalador.py | Entorno virtual, instalación de dependencias verificadas, comprobación y confirmación con único botón Cerrar. |
| lanzador.py | Selector servidor/cliente, IPv4, certificado, verificación de conexión. |
| conexion_inicio.py | Inicio directo en consola, comprobación HTTPS conjunta y seguimiento del supervisor. |
| iniciar_servidor.py | Bloqueo de arranque, inicialización, migración, apertura y cierre de servicios. |
| inicio_local.py | Entrada directa a los modos servidor y cliente. |
| Servidor.exe | Lanzador de consola x64: ejecuta inicio_local.py servidor. |
| Abrir_SEFEL.exe | Lanzador de consola x64: ejecuta inicio_local.py cliente; con opciones abre el selector avanzado. |
| herramientas/inicio_windows.c | Fuente de ambos ejecutables; utiliza la ruta del entorno instalado y conserva su salida. |
| verificar_bd.py | Inspección de tablas y estado de la base de datos. |
| cargar_datos_demo.py | Carga de datos de demostración para una instalación inicial. |
| respaldos.py | Copia SQLite consistente, integridad, cifrado y restauración con copia previa. |
| cambiar_clave.py | Recuperación local de cuentas por responsable del servidor; no obliga a cambiar claves. |
| herramientas_pruebas.py | Ejecuta el conjunto de pruebas con datos temporales. |
| requirements.txt | Dependencias de desarrollo y pruebas. |
| requirements-windows.lock | Dependencias directas y transitivas fijadas con hashes SHA-256. |
| verificar_instalacion.py | Verifica importaciones antes de considerar terminada la instalación. |
| manage.py | Comandos de mantenimiento propios de Django. |
| .gitignore | Excluye bases de datos centrales, claves, certificado local, registros, entorno y temporales. |
| sefel.db | Base inicial de demostración, separada de la base real. |
| servidor.db | Base real generada en el equipo servidor; no se incluye ni se debe subir al repositorio. |
| .sefel-private | Claves privadas del servidor, cifrado y firma; no se debe copiar a clientes ni GitHub. |

## Vistas y navegación

| Archivo | Responsabilidad |
|---|---|
| sefel/login.py | Entrada, mensajes genéricos ante credenciales incorrectas, limpieza de ambos campos y contador de bloqueo. |
| sefel/main_view.py | Obras y panel inicial; acceso al asistente de proyecto. |
| sefel/resources_view.py | Catálogo de recursos, precios, categorías y unidades; estado activo. |
| sefel/partidas_view.py | Maestro de partidas, códigos y unidades. |
| sefel/apu_view.py | Análisis de precios unitarios, recursos, consumos y costos. |
| sefel/budget_view.py | Presupuesto de ejecución por obra y partidas. |
| sefel/cotizaciones_view.py | Alta, antecedentes, partidas, emisiones, aprobación, exportación de ofertas. |
| sefel/expenses_view.py | Gastos reales, relación con partidas, fechas y edición. |
| sefel/compare_view.py | Comparación entre presupuesto y gasto real, desviaciones y detalle por partida. |
| sefel/reportes_view.py | Centro de reportes, formato PDF/Excel, destino y manejo de errores de exportación. |
| sefel/obra_form.py | Captura y validación de antecedentes de una obra. |
| sefel/asistente_view.py | Creación guiada de obra, partidas, recursos, APU y cotización en borrador. |
| sefel/transicion.py | Prepara la nueva vista detrás de la anterior y solo la sustituye al terminar, sin vaciar la ventana. |
| sefel/navegacion.py | Menú único y apertura de las nueve vistas con el mismo usuario y rol. |
| sefel/styles.py | Paleta, tipografía y colores corporativos. |
| sefel/interfaz_profesional.py | Menú superior, modales, avisos, filtros, accesos de administración y protección de interacción. |
| sefel/presentacion.py | Formato monetario, búsqueda normalizada, recuperación de selección y validación de entradas gráficas. |
| sefel/sincronizacion.py | Revisión periódica de cambios, conectividad y vigencia de sesión sin interferir con formularios. |
| sefel/configuracion.py | Versión, puertos, host y parámetros de conexión/verificación. |

## Negocio, datos y reportes

| Archivo | Responsabilidad |
|---|---|
| sefel/cliente_api.py | Proxy de operaciones: serializa petición, token y argumentos, interpreta errores. |
| sefel/database.py | Conexiones SQLite, esquema, hash de credenciales, catálogos, gastos, presupuestos y consultas. |
| sefel/validaciones.py | Reglas de texto, fecha, contacto, números, referencias, límites y validación de solicitudes. |
| sefel/identificadores.py | Migración y consulta de códigos únicos de registros y APU. |
| sefel/migracion_guiada.py | Preparación de categorías y compatibilidad del flujo guiado. |
| sefel/proyecto_guiado.py | Persistencia transaccional de los componentes creados mediante el asistente. |
| sefel/relaciones_gastos.py | Integridad de relación gasto/partida y comparación por ID estable. |
| sefel/idempotencia.py | Comprobantes de escritura en la misma transacción para altas compatibles ante reintentos. |
| sefel/cotizaciones.py | Tablas, detalle, cálculos y transiciones de estado de cotizaciones; traspaso transaccional. |
| sefel/reportes.py | Genera los cinco tipos de reporte PDF. |
| sefel/reportes_excel.py | Exporta los reportes Excel con celdas numéricas y control de texto. |
| sefel/pdf_cotizacion.py | Documento PDF de una cotización comercial. |
| sefel/archivo_pdf.py | Publicación controlada de archivos de reporte. |
| sefel/datos_empresa.py | Datos corporativos usados en documentos. |
| sefel/bloqueo_archivos.py | Bloqueos de archivos para impedir operaciones incompatibles simultáneas. |
| sefel/__init__.py | Identifica el paquete del cliente y lógica compartida. |

## Servidor/API

| Archivo | Responsabilidad |
|---|---|
| servidor/settings.py | Configuración Django, protección y parámetros de ejecución. |
| servidor/urls.py | Rutas de estado y de operaciones HTTP. |
| servidor/views.py | Recepción JSON, validación de token/rol y despacho de operaciones permitidas. |
| servidor/operaciones.py | Listas cerradas de catálogo, gestión y lectura. |
| servidor/seguridad.py | Cuentas, sesión única, token, bloqueo por intentos, expiración y auditoría. |
| servidor/certificados.py | Generación y manejo de certificados TLS locales. |
| servidor/secretos.py | Protección local de claves de la instalación; no deben copiarse o publicarse. |
| servidor/mantenimiento.py | Revisión de cambios, respaldo programado y estado de mantenimiento. |
| servidor/middleware.py | Controles HTTP de entrada y tamaño de solicitud. |
| servidor/servir.py | Arranque del servicio local mediante Cheroot. |
| servidor/wsgi.py y servidor/asgi.py | Puntos de entrada de Django. |
| servidor/__init__.py | Identifica el paquete de servicios Django. |

## Pruebas y documentación

Las pruebas automatizadas crean datos temporales y cubren validaciones, permisos,
integridad, exportación, respaldos, sesión y navegación. No ejecutarlas sobre bases
reales con scripts personalizados.

| Archivo de prueba | Cobertura |
|---|---|
| probar_actualizacion.py | Flujo base, sesión y bloqueo. |
| probar_validaciones.py | Entradas inválidas, contacto, firmas y transacciones. |
| probar_detalles.py | Búsqueda, gastos, actualización y comportamiento de formularios. |
| probar_estabilidad.py | Contador, sesión, recuperación, consistencia y exportación. |
| probar_api.py | Operaciones HTTP de Django, rol, token, validaciones y reintentos. |
| probar_final.py | Integración de seguridad y exportación; permisos, respaldo y Excel. |
| probar_interfaz_312.py | Regresión de sincronización, desplegables y reportes. |
| probar_calidad_313.py | Validaciones avanzadas, relaciones, concurrencia, vigencia y distribución. |
| probar_navegacion_314.py | Menú centralizado, nueve destinos y preservación de rol. |
| prueba_hito_02.py / prueba_servidor.py | Scripts históricos de comprobación de hitos, no parte del conjunto automatizado principal. |

## Conceptos a explicar

- **Separación de responsabilidades:** las vistas gestionan controles; la API
  controla permisos y la capa de datos aplica reglas y guarda la información.
- **Reutilización:** navegación, estilos, validaciones y presentación son
  componentes comunes. Corregirlas en un lugar evita inconsistencias.
- **Proxy:** `cliente_api.py` encapsula la comunicación cliente-servidor.
- **Transacciones:** si falla una parte del guardado de un proyecto o aprobación,
  se revierte la operación; las altas con comprobante evitan algunos duplicados.
- **Seguridad y disponibilidad:** la API valida entradas y sesiones, controla
  acceso por roles, utiliza TLS, y permite restaurar respaldos verificados.
  Un contador de 3 intentos bloquea 60 segundos según el servidor.
- **Alcance:** no afirmar sin prueba que se implementó un patrón formal solo por
  nombrarlo. No afirmar que todas las rutas fueron probadas físicamente en Windows
  si el resultado procede de una simulación automatizada.

## Evaluación y pendientes

La revisión de los 120 criterios de la versión 3.1.3 permanece disponible en
`Integracion_final/10_revision_313.md`. Esta actualización corrige la inconsistencia
del menú detectada durante uso real. Las prioridades siguientes son: pruebas
gráficas Windows con los dos roles, prueba en dos computadores, restauración de una
copia real en entorno separado, tamaño de pantalla y escala, edición concurrente
en todos los módulos (actualmente reforzada en gastos), auditoría por registro,
validación contextual según unidades y rendimiento con volúmenes elevados.
