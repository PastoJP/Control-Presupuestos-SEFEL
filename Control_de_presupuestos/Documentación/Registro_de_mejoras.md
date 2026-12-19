# Registro de mejoras

## Mejora 01 - Identidad visual corporativa

- Fecha: 26/11/2026
- Versión base: 2.0
- Tipo: Mejora estética.

### Cambios realizados
- Incorporación de los colores corporativos de SEFEL.
- Actualización del encabezado y botones principales.
- Corrección del color de selección del menú lateral.

### Justificación
Adaptar la interfaz a la identidad visual de la empresa.

### Resultado
Cambio visual completado.

### Pruebas
Se realizaron ocho comprobaciones de regresión,
verificando el inicio de sesión, la navegación,
los permisos de usuario y el cierre de sesión.

Resultado: 8 de 8 comprobaciones satisfactorias.

Estado: Completado.

---

## Mejora N.º 02 - Implementación del maestro de recursos

- Fecha: 27/11/2026
- Versión base: 2.0
- Requerimiento relacionado: HU-01 / RF-01
- Estado: Completado

### Objetivo

Incorporar un catálogo centralizado de recursos para
la elaboración de APU y presupuestos.

### Cambios realizados

- Respaldo preventivo de la base de datos.
- Creación de la tabla recursos en SQLite.
- Desarrollo de funciones de registro y consulta.
- Edición, activación y desactivación de recursos.
- Implementación de un buscador.
- Creación de la interfaz gráfica del maestro de recursos.
- Validación de los datos ingresados.
- Restricción de operaciones según el rol del usuario.
- Integración con todos los menús de navegación.

### Archivos modificados

- database.py
- sefel.db
- main_view.py
- budget_view.py
- expenses_view.py
- compare_view.py

### Archivos creados

- resources_view.py

### Resultado obtenido

El maestro de recursos funciona correctamente en
las pruebas realizadas. Se mantienen los permisos
de los usuarios y las funcionalidades anteriores.

No se reportaron defectos durante las pruebas.

### Evidencias

Las capturas de pantalla se encuentran documentadas
en la Evidencia N.º 02 del Registro de evidencias.

---

## Mejora N.º 03 - Implementación del maestro de partidas

**Fecha:** 27/11/2026  
**Versión base:** 2.0  
**Estado:** Completado

### Objetivo

Implementar un catálogo centralizado de partidas para organizar las
actividades constructivas utilizadas por la empresa y facilitar su
futura integración con el módulo APU.

### Cambios realizados

- Creación de la tabla partidas en SQLite.
- Implementación de funciones de registro, consulta y actualización.
- Validación de códigos únicos y campos obligatorios.
- Implementación de búsqueda por código, nombre y descripción.
- Incorporación de funciones de activación y desactivación.
- Creación de la interfaz gráfica del maestro de partidas.
- Diferenciación de permisos entre Administración y Gerencia.
- Integración del maestro de partidas en todos los módulos.
- Unificación del nombre de usuario y cierre de sesión en el menú lateral.

### Archivos modificados

- sefel/database.py
- sefel/main_view.py
- sefel/resources_view.py
- sefel/budget_view.py
- sefel/expenses_view.py
- sefel/compare_view.py

### Archivo creado

- sefel/partidas_view.py

### Resultado obtenido

El maestro de partidas funciona correctamente según las pruebas
manuales realizadas. Se comprobó la persistencia de los datos,
las validaciones y las restricciones de acceso según el rol.

No se reportaron defectos durante las pruebas ejecutadas.

La estructura queda preparada para su futura integración con
el módulo de Análisis de Precios Unitarios (APU).

Los cambios locales de sefel.db no se incluyen en el commit,
para evitar incorporar los registros ficticios de las pruebas.

---

## Mejora N.º 04 - Implementación del análisis de precios unitarios (APU)

**Fecha:** 28/11/2026

**Versión base:** 2.0

### Objetivo

Implementar un módulo de análisis de precios unitarios que permita
asociar recursos a las partidas, establecer sus cantidades y calcular
automáticamente los costos unitarios directos.

### Descripción del cambio

- Creación de la tabla apu_detalle en SQLite.
- Integración del maestro de recursos y el maestro de partidas.
- Incorporación de recursos a las partidas.
- Edición de cantidades de recursos asociados.
- Eliminación de asociaciones sin afectar los catálogos originales.
- Cálculo automático de subtotales y costos unitarios directos.
- Actualización de costos según los precios del maestro de recursos.
- Validación de cantidades y prevención de asociaciones duplicadas.
- Control de recursos y partidas inactivas.
- Diferenciación de permisos entre Administración y Gerencia.
- Integración del módulo APU en el menú lateral.

### Archivos modificados

- database.py
- sefel.db (base de datos local)
- main_view.py
- resources_view.py
- partidas_view.py
- budget_view.py
- expenses_view.py
- compare_view.py

### Archivos creados

- apu_view.py

### Justificación

La implementación del APU permite centralizar el cálculo de costos
de las actividades constructivas, utilizando los recursos registrados
previamente y reduciendo la necesidad de realizar cálculos manuales.

Además, establece una base para la posterior elaboración de
presupuestos mediante partidas y costos unitarios.

### Pruebas realizadas

| Tipo de prueba | Ejecutadas | Satisfactorias |
|---|---:|---:|
| Base de datos | 17 | 17 |
| Funcionales | 7 | 7 |
| Validación de cantidades | 6 | 6 |
| Validación de operaciones | 6 | 6 |
| Control de estados | 5 | 5 |
| Permisos de Gerencia | 8 | 8 |
| Navegación | 12 | 12 |
| Cierre de sesión | 6 | 6 |
| Regresión | 10 | 10 |
| Comprobaciones finales | 2 | 2 |
| **Total** | **79** | **79** |

### Resultado obtenido

Se implementó un módulo funcional de análisis de precios unitarios,
integrado con los maestros de recursos y partidas.

Se ejecutaron 79 casos de prueba manuales, obteniendo resultados
satisfactorios en todos ellos, sin defectos reportados durante
su ejecución.

### Alcance actual

El módulo calcula costos unitarios directos utilizando los precios
vigentes del maestro de recursos. No incorpora todavía gastos
generales, utilidad, impuestos ni conservación histórica de precios
en los presupuestos.

**Estado:** Completado.

---

## Mejora N.º 05 - Implementación de presupuestos mediante APU

**Fecha:** 29/11/2026

**Versión base:** 2.0

### Objetivo

Integrar el módulo de presupuestos con el maestro de partidas y el análisis de precios unitarios, permitiendo calcular automáticamente los costos presupuestados de cada obra.

### Cambios realizados

- Ampliación de la tabla de presupuestos en SQLite.
- Conservación de los presupuestos registrados anteriormente.
- Integración de partidas con APU válido.
- Cálculo automático del monto presupuestado.
- Almacenamiento del precio unitario histórico.
- Validación de cantidades y montos.
- Confirmación previa al registro.
- Incorporación de una tabla detallada de presupuestos.
- Filtrado de presupuestos por obra.
- Visualización del total presupuestado.
- Restricción del registro de presupuestos al perfil de Administración.

### Archivos modificados

- `sefel/database.py`
- `sefel/budget_view.py`
- `sefel.db` (actualización local de su estructura).

### Justificación

La implementación permite reducir los errores de cálculo e ingreso manual de información, centralizando los costos mediante el análisis de precios unitarios y conservando los valores históricos de cada presupuesto.

### Observaciones

Queda pendiente consolidar la comprobación de los precios históricos frente a modificaciones posteriores del APU. El módulo de comparación de costos continúa relacionando los registros mediante el nombre de la partida.

### Estado

Completado funcionalmente.

---

## Mejora N.º 06 – Preparación de la arquitectura cliente-servidor

**Fecha:** 30/11/2026

**Versión base:** 2.0

**Versión en desarrollo:** 3.0

### Objetivo

Preparar la arquitectura cliente-servidor mediante Django,
manteniendo el funcionamiento de la aplicación existente.

### Cambios realizados

- Creación de la rama version-3.0.
- Configuración del entorno virtual de Python.
- Instalación de Django 6.1.3.
- Instalación de Django REST Framework 3.18.3.
- Creación del archivo requirements.txt.
- Creación de la estructura inicial del servidor Django.
- Implementación de la ruta api/estado/.
- Incorporación de nuevas reglas en .gitignore.

### Justificación

Preparar el sistema para la futura centralización de datos
y comunicación entre diferentes computadores, permitiendo
la sincronización entre Administración y Gerencia.

### Pruebas realizadas

| ID | Prueba | Resultado |
|---|---|---|
| CS-01 | Inicio del servidor Django | Correcto |
| CS-02 | Respuesta JSON y HTTP 200 | Correcto |
| CS-03 | Apertura de Tkinter | Correcto |
| CS-04 | Inicio de sesión Administración | Correcto |
| CS-05 | Módulo Obras | Correcto |
| CS-06 | Módulo Recursos | Correcto |
| CS-07 | Módulo Partidas | Correcto |
| CS-08 | Módulo APU | Correcto |
| CS-09 | Módulo Presupuestos | Correcto |
| CS-10 | Módulo Gastos | Correcto |
| CS-11 | Comparar costos | Correcto |
| CS-12 | Cierre de sesión | Correcto |
| CS-13 | Inicio de sesión Gerencia | Correcto |
| CS-14 | Restricciones de Gerencia | Correcto |

### Resultado obtenido

- Pruebas realizadas: 14.
- Pruebas satisfactorias: 14.
- Pruebas fallidas: 0.

Resultados confirmados por el equipo de desarrollo.

### Limitaciones

- Base de datos centralizada pendiente.
- Comunicación entre Tkinter y Django pendiente.
- Microservicios independientes pendientes.
- Servidor configurado únicamente para desarrollo local.
- Django REST Framework instalado, pero todavía no utilizado.

### Estado

Etapa inicial completada.



---

## Mejora N.º 07 – Centralización de la base de datos mediante Django

**Fecha:** 01/12/2026

**Versión base:** 2.0

**Versión en desarrollo:** 3.0

### Objetivo

Preparar la gestión centralizada de los datos mediante
Django, conservando la información existente.

### Cambios realizados

- Creación de una copia de la base de datos original.
- Configuración de servidor.db en Django.
- Adaptación de las funciones de conexión.
- Incorporación de la variable SEFEL_DB_PATH.
- Activación de restricciones de claves foráneas.
- Configuración del tiempo de espera de SQLite.
- Creación de herramientas de comprobación.
- Exclusión de servidor.db mediante .gitignore.

### Archivos creados

- verificar_bd.py
- prueba_servidor.py

### Archivos modificados

- sefel/database.py
- servidor/settings.py
- .gitignore

### Pruebas realizadas

| Prueba | Resultado |
|---|---|
| Integridad de la base original | Correcto |
| Integridad de la base del servidor | Correcto |
| Comparación de cantidad de registros | Correcto |
| Verificación de claves foráneas | Correcto |
| Reconocimiento de tablas desde Django | Correcto |
| Conexión a la base original | Correcto |
| Conexión a la base del servidor | Correcto |
| Lectura de registros | Correcto |
| Escritura de registros | Correcto |
| Persistencia de datos | Correcto |
| Separación de bases de datos | Correcto |
| Limpieza de registros temporales | Correcto |

### Correcciones realizadas

Se corrigió un error de localización de la base de datos
original durante la ejecución del archivo de pruebas.

Se utilizó BASE_DIR de Django para resolver correctamente
la ubicación del archivo.

### Resultado obtenido

- Comprobaciones satisfactorias: 12 de 12.
- Tablas reconocidas: 7 de 7.
- Registros conservados: 25 en cada base.
- Errores de integridad: 0.
- Errores de claves foráneas: 0.

### Limitaciones

- Tkinter todavía utiliza la base de datos local.
- Comunicación remota pendiente.
- Sincronización entre computadores pendiente.
- No se ha comparado individualmente cada registro.

### Estado

Etapa completada.

---

## Mejora N.º 08 – Integración de microservicios, seguridad y sincronización

**Fecha:** 01/12/2026

**Versión base:** 2.0

**Versión en desarrollo:** 3.0

### Objetivo

Implementar una arquitectura cliente-servidor que permita
centralizar las operaciones del sistema y compartir información
entre diferentes computadores conectados a una misma red.

### Descripción de la mejora

Se incorporó la comunicación entre Tkinter y Django mediante
solicitudes HTTP y respuestas JSON.

Las operaciones se distribuyeron en tres servicios ejecutados
en procesos independientes.

| Servicio | Puerto | Responsabilidad |
|---|---|---|
| Autenticación | 8000 | Usuarios y sesiones |
| Catálogos | 8001 | Recursos, partidas y APU |
| Gestión | 8002 | Obras, presupuestos y gastos |

### Cambios realizados

- Comunicación entre Tkinter y Django mediante una API.
- Centralización de las operaciones de base de datos.
- Autenticación mediante tokens.
- Bloqueo temporal después de tres intentos fallidos.
- Validación de roles y permisos desde el servidor.
- Adaptación de los módulos existentes.
- Sincronización periódica de información.
- Detección de problemas de conexión.
- Administración del cierre de sesión.
- Inicio conjunto de los tres servicios.

### Archivos creados

- iniciar_servidor.py
- servidor/seguridad.py
- servidor/operaciones.py
- sefel/configuracion.py
- sefel/cliente_api.py
- sefel/sincronizacion.py

### Archivos modificados

- app.py
- servidor/settings.py
- servidor/views.py
- servidor/urls.py
- sefel/login.py
- sefel/main_view.py
- sefel/resources_view.py
- sefel/partidas_view.py
- sefel/apu_view.py
- sefel/budget_view.py
- sefel/expenses_view.py
- sefel/compare_view.py
- sefel/obra_form.py

### Pruebas realizadas

| Caso | Descripción | Resultado |
|---|---|---|
| CP-024 | Autenticación y bloqueo | Aprobado |
| CP-025 | Roles y permisos | Aprobado en interfaz |
| CP-026 | Catálogos y APU | Pendiente de registro |
| CP-027 | Módulos de gestión | Pendiente de registro |
| CP-028 | Sincronización | Pendiente de confirmación |
| CP-029 | Desconexión y recuperación | Pendiente de confirmación |
| CP-030 | Cierre de sesión | Aprobado en interfaz |

### Principios de seguridad

**Confidencialidad:** autenticación mediante credenciales,
sesiones y restricciones de acceso según el rol.

**Integridad:** centralización de las operaciones y control
de modificaciones desde el servidor.

**Disponibilidad:** detección de interrupciones de comunicación
y recuperación del acceso cuando el servidor vuelve a estar
disponible.

### Limitaciones

Los servicios se ejecutan en procesos independientes, pero
comparten una base de datos SQLite.

La comunicación HTTP está destinada a un entorno académico
y una red local controlada.

Para una implementación productiva será necesario incorporar
HTTPS y una infraestructura de despliegue adecuada.

### Resultado obtenido

Se comprobó el inicio de los tres servicios Django y el
funcionamiento del inicio de sesión mediante la aplicación
de escritorio.

El equipo informó un funcionamiento general satisfactorio.

### Estado

Implementado, con validaciones específicas pendientes de registro.

---

## Mejora N.º 09 – Implementación de cotizaciones, partidas, APU y reportes PDF

**Fecha:** 01/12/2026  
**Versión:** 3.0  
**Estado:** Implementada y validada mediante pruebas funcionales manuales.

### Objetivo

Completar el proceso de elaboración, emisión y aprobación de cotizaciones,
utilizando las partidas y los análisis de precios unitarios registrados
en el sistema.

Incorporar la generación de documentos PDF y vincular las cotizaciones
aprobadas con los presupuestos de ejecución de las obras.

### Cambios realizados

- Implementación del módulo de cotizaciones.
- Registro y edición de antecedentes del cliente.
- Incorporación de partidas mediante sus respectivos APU.
- Edición de cantidades y eliminación de partidas.
- Cálculo automático de costos directos, gastos generales, utilidad e IVA.
- Conservación de los precios unitarios históricos.
- Incorporación de los estados En elaboración, Emitido, Aprobado y No aplica.
- Generación de cotizaciones en formato PDF.
- Adaptación del documento comercial tomando como referencia el Excel de SEFEL.
- Incorporación de antecedentes corporativos, vigencia, consideraciones y firmas.
- Creación de un módulo independiente de Reportes.
- Vinculación de cotizaciones aprobadas con obras existentes.
- Traspaso automático de partidas al presupuesto de ejecución.
- Prevención de aprobaciones y traspasos duplicados.
- Conservación del historial de cotizaciones canceladas.
- Control de acceso diferenciado entre Administración y Gerencia.
- Actualización de la base de datos sin eliminar los registros anteriores.

### Reportes implementados

1. Listado de recursos.
2. Detalle de análisis de precios unitarios.
3. Listado de partidas.
4. Presupuesto detallado.
5. Resumen de presupuestos.

Los cinco reportes pueden generarse en formato PDF desde el módulo
Reportes, disponible en el menú lateral del sistema.

### Justificación

Esta mejora permite integrar los recursos, partidas y análisis de precios
unitarios dentro de un proceso completo de elaboración de cotizaciones.

La aprobación de una cotización permite continuar con el control
presupuestario de una obra, evitando registrar manualmente las mismas
partidas y cantidades.

La separación entre el valor comercial y el costo directo de ejecución
permite mantener un control adecuado de los costos presupuestados.

### Resultados de las pruebas

| Código | Caso de prueba | Resultado |
|---|---|---|
| CP-031 | Creación de cotizaciones | Aprobada |
| CP-032 | Incorporación de partidas y cálculos | Aprobada |
| CP-033 | Exportación de cotización a PDF | Aprobada |
| CP-034 | Generación de reportes | Aprobada |
| CP-035 | Aprobación y traspaso de cotización | Aprobada |
| CP-036 | Prevención de aprobaciones duplicadas | Aprobada |
| CP-037 | Cancelación de cotizaciones | Aprobada |
| CP-038 | Control de acceso desde Gerencia | Aprobada |

### Resumen de validaciones funcionales

| Grupo de pruebas | Aprobadas | Fallidas |
|---|---:|---:|
| Gestión de cotizaciones | 11 | 0 |
| Exportación de cotizaciones a PDF | 10 | 0 |
| Módulo de reportes | 10 | 0 |
| Aprobación y traspaso | 15 | 0 |
| Total | 46 | 0 |

Las validaciones anteriores corresponden a pruebas funcionales manuales
agrupadas en los ocho casos de prueba de la documentación evidencial.

### Resultado económico de la prueba

Se utilizó la cotización N.º 0001, correspondiente al proyecto
Construcción de radier.

| Partida | Cantidad | Precio unitario | Subtotal |
|---|---:|---:|---:|
| Hormigonado | 10 | $127.000 | $1.270.000 |
| Excavación manual | 5 | $22.500 | $112.500 |

| Concepto | Monto |
|---|---:|
| Costo directo | $1.382.500,00 |
| Gastos generales (12%) | $165.900,00 |
| Utilidad (15%) | $207.375,00 |
| Neto | $1.755.775,00 |
| IVA (19%) | $333.597,25 |
| Total comercial | $2.089.372,25 |

Al aprobar la cotización, las dos partidas fueron traspasadas
correctamente a la obra Construcción de radier - Prueba,
generando un presupuesto directo de $1.382.500.

### Seguridad e integridad

- Restricción de operaciones administrativas según el rol del usuario.
- Validación de los cambios de estado de las cotizaciones.
- Bloqueo de modificaciones sobre cotizaciones aprobadas.
- Uso de transacciones para garantizar la integridad del traspaso.
- Prevención de registros duplicados.
- Conservación de los datos y precios históricos.

### Evidencias

Las capturas de pantalla y los resultados detallados se encuentran
registrados en los documentos de registro de cambios y documentación
evidencial del proyecto SEFEL.

### Observaciones y mejoras pendientes

- Validación adicional del formato de RUT y correo electrónico.
- Verificación específica de persistencia de antecedentes comerciales.
- Verificación de consideraciones comerciales personalizadas en el PDF.
- Mejoras visuales menores del documento PDF.
- Incorporación de datos representativos del Excel de SEFEL.
- Pruebas finales de seguridad, rendimiento y estrés.
- Validación de sincronización entre computadores.
- Implementación de respaldo y recuperación de la base de datos.
- Preparación de la instalación y manual de usuario.

Estas actividades serán abordadas durante la etapa final del proyecto.

### Conclusión

La implementación permitió completar el flujo de elaboración,
emisión, aprobación y cancelación de cotizaciones, incorporando
la generación de documentos PDF y el traspaso de partidas
a los presupuestos de ejecución.

Las funcionalidades evaluadas mediante las pruebas manuales
obtuvieron resultados satisfactorios.

---

## Mejora N.º 10 – Automatización de instalación, sincronización y respaldo de datos

**Fecha:** 01/12/2026

**Versión:** 3.0

### Objetivo

Facilitar la instalación, ejecución y recuperación de información del sistema SEFEL, preparando el prototipo para su demostración y utilización desde diferentes equipos.

### Cambios implementados

- Automatización de instalación de dependencias.
- Creación de archivos BAT para servidor y cliente.
- Carga de datos de demostración basados en el Excel SEFEL.
- Verificación automática de disponibilidad de servicios.
- Validación de sincronización entre Administración y Gerencia.
- Creación de respaldos mediante SQLite Backup API.
- Verificación de integridad y relaciones de la base de datos.
- Restauración de información con respaldo preventivo.
- Invalidación de sesiones antiguas después de restaurar.
- Exclusión de respaldos y archivos temporales mediante gitignore.

### Archivos creados

- Instalar.bat
- Abrir_SEFEL.bat
- Abrir_Cliente.bat
- cargar_datos_demo.py
- verificar_servicios.py
- respaldos.py
- Respaldos_SEFEL.bat

### Archivos modificados

- iniciar_servidor.py
- .gitignore
- Registro_de_mejoras.md

### Datos de demostración

| Elemento | Cantidad |
|---|---:|
| Recursos | 24 |
| Partidas | 3 |
| Asociaciones APU | 25 |
| Cotizaciones | 1 |
| Obras | 1 |

### Resultados comerciales

| Concepto | Monto redondeado |
|---|---:|
| Costo directo | $17.930.895 |
| Gastos generales | $2.151.707 |
| Utilidad | $2.689.634 |
| Neto | $22.772.236 |
| IVA | $4.326.725 |
| Total | $27.098.961 |

Los valores visualizados coinciden con el Excel de referencia a pesos enteros.

### Pruebas realizadas

| ID | Prueba | Estado |
|---|---|---|
| CP-039 | Ejecución simultánea de usuarios | Aprobada |
| CP-040 | Sincronización automática | Aprobada |
| CP-041 | Carga de datos de demostración | Aprobada |
| CP-042 | Validación de cotización | Aprobada |
| CP-043 | Aprobación y traspaso | Aprobada |
| CP-044 | Prevención de duplicidad y persistencia | Aprobada |
| CP-045 | Disponibilidad de servicios | Aprobada |
| CP-046 | Creación y verificación de respaldos | Aprobada |
| CP-047 | Recuperación de la base de datos | Aprobada |

### Resultado

Se validó el funcionamiento simultáneo de los usuarios, la sincronización de obras y recursos, la carga de datos de demostración y los mecanismos de respaldo y recuperación.

### Actividades pendientes

- Instalación automática desde una clonación nueva.
- Comunicación entre computadores físicos.
- Mejoras de usabilidad y navegación.
- Lanzador gráfico e instalador para clientes.
- Pruebas avanzadas de seguridad.
- Pruebas de rendimiento, carga y estrés.
- Pruebas finales de regresión.

### Limitaciones

- La comunicación utiliza HTTP sin cifrado.
- Los respaldos no se encuentran cifrados.
- La restauración requiere detener manualmente el servidor.
- Los servicios comparten una base de datos centralizada.
- Las leyes sociales del ejemplo se representan mediante costos asociados a mano de obra.

**Estado:** Implementado y validado mediante pruebas locales.


## SEFEL 3.1.4

- Menú lateral compartido por las nueve vistas; Cotizaciones ya no depende de Obras.
- Se conserva el rol y la sesión, y se retira navegación duplicada.
- Documentación del código y de actualización GitHub.
- Regresión automatizada: 119 pruebas aprobadas, incluyendo siete de navegación. Prueba gráfica Windows pendiente.

## 3.1.5 — Distribución revisada
- Instalación transparente desde código fuente, versiones y hashes de dependencias,
  sin creación automática de accesos ni ejecución de PowerShell.
- Se mantiene el comportamiento de la aplicación. Validación final en Windows y
  análisis por Bitdefender pendientes.

## 3.1.6 — Experiencia de instalación
- Preparación del instalador de distribución convencional para facilitar
  el uso por clientes sin terminal. Se conserva el asistente gráfico original.
- Se añaden comprobaciones de cancelación y fallos sin presentar falsos éxitos.
- Pendiente generación y validación del instalador en Windows.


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
