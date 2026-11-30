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