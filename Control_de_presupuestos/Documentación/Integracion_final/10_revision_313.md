# Revisión de calidad SEFEL 3.1.3

Esta entrega mantiene el alcance, la estructura de microservicios, la base de demostración y las cuentas existentes. Los 120 puntos son **criterios de revisión**, no 120 errores confirmados. Se distingue lo incorporado, lo que ya existía, lo parcial y lo que falta verificar o implementar. No se certifica que la aplicación esté libre de defectos.

- **N:** incorporado o reforzado en esta revisión; cuando es interfaz requiere además una comprobación gráfica.
- **E:** comportamiento existente que se conserva (por código y/o pruebas de regresión).
- **P:** cobertura parcial; se indica qué queda fuera.
- **W:** requiere comprobación práctica en Windows 11.
- **D:** mejora pendiente, no implementada en su totalidad.

| Nº | Criterio | Estado | Alcance / evidencia o siguiente prueba |
|---:|---|:---:|---|
| 1 | Asociar gasto a partida | N | FK opcional y selector por obra; código y nombre en pantalla. |
| 2 | Nombres incoherentes | N | Rechaza nombres solo numéricos, símbolos, pictogramas y vacíos. |
| 3 | Categoría y unidad | N | Selección o texto descriptivo; admite m² y %. |
| 4 | Notación científica | N | Se rechaza cuando se ingresa como texto. |
| 5 | Decimales y miles | N | Formato chileno en importes; cantidades con decimal explícito. |
| 6 | Montos positivos diminutos | P | Gasto mínimo 0,01, hasta dos decimales; precios y consumos técnicos conservan precisión. |
| 7 | Moneda CLP uniforme | N | Utilidad compartida de presentación monetaria y agrupación coherente. |
| 8 | RUT | N | Dígito verificador y formato normalizado, opcional. |
| 9 | Correo | N | Formato de usuario y dominio; no comprueba existencia del buzón. |
| 10 | Teléfono | N | Longitud y sintaxis coherentes; no verifica titularidad. |
| 11 | Fecha futura de gasto | N | Fecha real entre 2000 y hoy. |
| 12 | Porcentajes extremos | P | Límite común y advertencias en asistente; no todas las pantallas tienen confirmación específica. |
| 13 | Obra duplicada | P | Reintento idéntico protegido; nombres homónimos legítimos se admiten. |
| 14 | Recursos y partidas duplicados | N | Comparación de nombres y avisos; duplicados APU rechazados. |
| 15 | Presupuesto o cotización cero | P | Advertencias en asistente y aprobación; no se impone una prohibición global. |
| 16 | Enteros según unidad | D | Cantidades fraccionarias permitidas; falta catálogo de reglas por unidad validado por SEFEL. |
| 17 | Error en campo | P | Formularios principales enfocan el campo inválido; no todos los diálogos. |
| 18 | Navegación teclado | P | Copia de tablas y recorrido de Tk; falta revisar atajos y tabulación de todas las ventanas. |
| 19 | Escalado | W | Revisar 100%, 125% y 150% en monitor Windows. |
| 20 | Conservar datos tras error | E | Pruebas de formulario y de consulta fallida. |
| 21 | Aprobación vencida | N | Confirmación explícita también validada por servidor. |
| 22 | Cambio de precio al confirmar | E | Precio esperado en presupuesto; prueba de precio cambiado. |
| 23 | Históricos de recurso inactivo | E | Desactivación lógica, histórico conservado. |
| 24 | Ediciones simultáneas | P | Revisión optimista en gastos; falta generalizar a otros registros. |
| 25 | Partida inactiva | E | La base y las operaciones validan partidas disponibles. |
| 26 | Doble guardado | P | Comprobante atómico en alta de obra, gasto y asistente; no en toda escritura. |
| 27 | Exceso de gasto | E | Comparación y alertas vigentes. |
| 28 | División por cero | E | Comparación protege presupuesto en cero. |
| 29 | Gasto no presupuestado | N | Se diferencia mediante selector y confirmación de texto personalizado. |
| 30 | Roles interfaz | E | Gerencia consulta y servidor impide escritura. |
| 31 | Indicador de carga | P | Lanzador e instalación con progreso; no todas las llamadas lentas. |
| 32 | Estado conexión | E | Revisión de servicios y estado visible. |
| 33 | Ruta de exportación y respaldo | N | Diálogo de apertura de reporte con destino; respaldo muestra ruta. |
| 34 | Abrir reporte | N | Opción después de exportación correcta en Windows. |
| 35 | Espacio de respaldo | N | Comprueba espacio antes de crear copia. |
| 36 | Restauración corrupta | E | Rechaza copia inválida y conserva base. |
| 37 | Listados vacíos | P | Mensajes y estados en varias vistas, falta recorrido gráfico completo. |
| 38 | Conservar filtros y selección | E | Pruebas de refresco y selección por ID. |
| 39 | Ejemplos de datos | P | Mensajes RUT, teléfono, fecha y números; no cada campo tiene texto auxiliar. |
| 40 | Cierre abrupto | P | Transacciones y expiración de sesión; no recuperación de borradores tras caída. |
| 41 | Etiquetas obligatorias | P | Validación de obligatorios; falta uniformar asteriscos. |
| 42 | Espacios sobrantes | N | Normalización de campos estructurados. |
| 43 | Contador de caracteres | D | Límites aplicados en servidor; contador visible general pendiente. |
| 44 | Pegado enorme | E | Longitud máxima de entradas y tamaño de solicitud. |
| 45 | Límite del resultado | N | Verificación de totales de proyecto, presupuesto y cotización. |
| 46 | Subtotal antes de guardar | P | Vista previa del asistente y APU; no todos los formularios. |
| 47 | Calendario | N | Selector de fechas en Gastos. |
| 48 | Autor y fecha de modificación | P | Auditoría por operación y usuario; falta historial por registro con cambios anterior/nuevo. |
| 49 | Salir con cambios sin guardar | P | Confirmación y preservación en formularios principales; verificar todos los diálogos. |
| 50 | Formularios duplicados | P | Ventanas modales y sincronización suspendida; falta revisión de todos los botones. |
| 51 | Cuenta deshabilitada | E | Revocación y validación de sesión. |
| 52 | Bloqueo persistente | E | Contador del servidor, bloqueo 60 s. |
| 53 | Secretos en registros | E | Auditoría sin cuerpos, contraseñas o tokens. |
| 54 | Verificación inicial | N | Dependencias, tres servicios y entorno comprobados. |
| 55 | Dos servidores | E | Bloqueos de servicios, verificación en lanzador. |
| 56 | Git ignore | E | Excluye base central, entorno, registros y claves. |
| 57 | Migración no destructiva | N | Columnas de gastos y comprobantes añadidos sin borrar registros. |
| 58 | Tildes en exportación | P | Texto Unicode y pruebas de exportación; revisar fuentes para otros alfabetos. |
| 59 | PDF largo | W | Probar reportes extensos y nombres largos en visor Windows. |
| 60 | Mensaje de error útil | E | Errores específicos de validación, red, permisos y archivos. |
| 61 | Código no reutilizable | N | Siguiente ID con sqlite_sequence, no máximo de filas únicamente. |
| 62 | Referencias protegidas | N | Relación nueva de gastos, FK y restricciones previas. |
| 63 | Aprobación parcial | E | Aprobación y traspaso en transacción. |
| 64 | Estados de cotización | E | Reglas de transición en servidor. |
| 65 | Alerta próximo vencimiento | P | Confirmación de vencida; falta aviso anticipado configurable. |
| 66 | Unidad junto a cantidad | P | En tablas y selectores; faltan algunos campos de entrada. |
| 67 | Cancelar edición | E | Cancelación disponible y pruebas en vista. |
| 68 | Botones sin selección | P | Se validan selecciones; no todos se deshabilitan visualmente. |
| 69 | Limpiar filtros | N | Acciones de limpieza en vistas principales. |
| 70 | Contar coincidencias | D | Falta indicador uniforme de resultados filtrados. |
| 71 | Copiar código | N | Ctrl+C copia los valores de filas seleccionadas. |
| 72 | Encabezado por tipo | N | Orden de fecha corregido además de números/texto. |
| 73 | Sesión vencida al guardar | E | API rechaza token expirado. |
| 74 | Rollback | N | Pruebas de transacción y límites de totales. |
| 75 | Relaciones en servidor | N | Rechaza partida perteneciente a otra obra. |
| 76 | Respaldo concurrente | E | API SQLite backup y comprobación de integridad. |
| 77 | Último respaldo | E | Administración muestra último respaldo verificado. |
| 78 | Limpieza temporales | E | Los archivos parciales no se publican en errores controlados. |
| 79 | Instalación sin admin Windows | W | Accesos del usuario actual, requiere prueba en cuenta estándar. |
| 80 | Datos masivos | D | Falta evaluación de rendimiento y paginación. |
| 81 | Opcionales vacíos | E | RUT, correo, dirección, descripción opcionales. |
| 82 | Fecha original | P | Cotizaciones conservan fecha; falta trazabilidad universal de creación. |
| 83 | Ausencia frente a cero | P | Campos obligatorios y monto positivo; cero válido en precios y porcentajes. |
| 84 | Confirmar obra al aprobar | N | Resumen con folio, obra y total antes de traspasar. |
| 85 | Actualizar precio previo | P | Precio esperado en presupuesto y borrador; no bloqueo universal de cotizaciones editadas. |
| 86 | Precio histórico frente a actual | E | Cotización y partida presupuestada conservan valores históricos. |
| 87 | No presupuestado frente a exceso | N | Vinculación de gasto permite comparación por partida y gasto adicional. |
| 88 | Códigos históricos de inactivos | E | Códigos no modificables por API y desactivación lógica. |
| 89 | Metadatos de reporte | P | Fecha/proyecto/datos disponibles; no todos incluyen usuario emisor. |
| 90 | Nombre de archivo Windows | P | Diálogo nativo, extensión y errores controlados; probar nombres reservados. |
| 91 | Reporte vacío | E | Advertencias para registros no disponibles. |
| 92 | Estilo de botones | P | Estilo SEFEL existente y nuevo instalador; falta revisión visual total. |
| 93 | Orden consistente | N | Encabezados ordenables y fechas cronológicas. |
| 94 | Contraste | W | Comprobar legibilidad, estados y modo de alto contraste. |
| 95 | Fallo del instalador | N | Reintento, registro, verificación y botón Finalizar. |
| 96 | TLS inválido | E | Cliente no desactiva verificación; pruebas de autorización TLS. |
| 97 | Restauración con clave | E | Respaldo autenticado y cifrado; conservar clave privada separada. |
| 98 | Validación centralizada | N | Reglas compartidas ampliadas, API valida firma y tipos. |
| 99 | Código duplicado | P | Helpers de formato, validación y migraciones; no refactor completo. |
| 100 | Documentación | N | Registro, guía de actualización y revisión de 120 criterios. |
| 101 | Foco inicial | P | Foco en primer error; revisar foco inicial de cada ventana. |
| 102 | Desplazamiento | W | Probar ventanas y listados con resolución pequeña. |
| 103 | Tablas con teclado | N | Ctrl+C y selección nativa. |
| 104 | Rueda en desplegable | N | Previene cambio accidental cuando el selector está cerrado. |
| 105 | Texto cortado | W | Revisar nombres largos, etiquetas y resoluciones Windows. |
| 106 | Alta frente a edición | E | Formularios y botones diferenciados. |
| 107 | Campos tras guardar | E | Limpieza solo tras confirmación del servidor; pruebas de fallo. |
| 108 | Editar sin cambios | P | Detecta sin cambios en gastos y recursos; no generalizado. |
| 109 | Precio afecta APU | N | Advierte al modificar recurso; histórico no se recalcula retroactivamente. |
| 110 | Confirmaciones críticas | N | Confirmación de aprobación, montos cero y gasto adicional. |
| 111 | Superposición de diálogos | W | Prueba manual de ventanas y modales. |
| 112 | Cierre con X | P | Instalador y ventana del servidor controlan cierre; revisar formularios secundarios. |
| 113 | Monitor pequeño | W | Prueba 1366×768 y escala 125%. |
| 114 | Excel numérico | E | Celdas reales numéricas, prueba con openpyxl. |
| 115 | Fórmulas como texto | E | Evita fórmula inyectada en exportación, prueba de contenido. |
| 116 | Sobrescribir reporte | E | Diálogo nativo y escritura temporal; prueba de fallo preserva archivo. |
| 117 | SQLite ocupado | E | Tiempo de espera y respuesta operativa específica. |
| 118 | Permisos API | E | Token Bearer y autorización por rol probados. |
| 119 | Registro de errores | N | Registro de inicio, de instalación y auditoría de operaciones. |
| 120 | Extremo a extremo | P | Regresión automatizada con BD temporal y HTTP Django; falta sesión real en dos equipos Windows. |

## Balance de revisión

- Incorporados o reforzados: 39.
- Existentes conservados: 37.
- Parciales: 32.
- Verificación manual Windows pendiente: 8.
- Implementación adicional pendiente: 4.

## Comprobación manual imprescindible antes de entregar

1. Extraer completamente el ZIP en una carpeta de prueba Windows. Instalar con cuenta estándar, verificar progreso, Finalizar y accesos.
2. Abrir SEFEL desde el acceso directo, comprobar los tres servicios y acceder con las credenciales existentes.
3. Crear obra mediante asistente, probar entradas imposibles y cantidades decimales válidas, cancelar y reabrir.
4. Crear y editar un gasto enlazado a partida. Registrar un gasto no presupuestado. Revisar comparación.
5. Emitir y aprobar una cotización; comprobar precios históricos y registros en Gerencia.
6. Exportar los cinco reportes a PDF y Excel; abrirlos, repetir con archivos abiertos y cancelar.
7. Crear respaldo cifrado, validar y restaurar una copia en una instalación de prueba, no sobre datos reales.
8. Fallar tres veces el acceso y medir los 60 segundos. Probar sesión única desde otro equipo.
9. Probar Windows con resolución pequeña, escala 125%, navegación de teclado y cierre de ventanas.
10. Confirmar que registros, identidades, claves y contraseñas previas siguen intactos.

No mostrar contraseñas ni claves privadas en las evidencias académicas. Registrar resultado real, captura y observación por cada prueba.
