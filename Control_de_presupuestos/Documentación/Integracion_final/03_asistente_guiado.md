# Hito 03 — Asistente guiado e interfaz (75 %)

## Objetivo
Integrar el flujo de creación de obras, partidas, APU, cantidades y cotización en una ventana modal, conservando la seguridad y los identificadores del hito anterior.

## Cambios y justificación
- Navegación por nombres de secciones, sin numeración, con colores corporativos y sección activa destacada.
- Reutilización de partidas presupuestables y recursos activos; creación de nuevos registros y revisión estimada de costos.
- Guardado transaccional mediante BEGIN IMMEDIATE: una operación fallida revierte los cambios. Los precios se consultan en el servidor.
- Operación incorporada al catálogo autorizado de gestión; conserva la restricción de escritura a Administración.
- Acceso a Cotizaciones desde Obras y revocación de sesión al cerrar la ventana principal.
- Se conservan los comentarios y documentación previos. La aprobación se realiza en Cotizaciones, no dentro del asistente.

## Archivos incorporados o modificados
- `sefel/asistente_view.py`
- `sefel/proyecto_guiado.py`
- `probar_actualizacion.py`
- `servidor/views.py`
- `servidor/operaciones.py`
- `sefel/main_view.py`
- `app.py`

## Pruebas ejecutadas
Sintaxis de todos los archivos Python: correcta. Pruebas sobre copia temporal de sefel.db, no sobre datos del usuario. Resultado real de ejecución de `python probar_actualizacion.py`:

```text
test_bloqueo (__main__.Pruebas.test_bloqueo) ... /usr/lib/python3.13/unittest/mock.py:799: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x7f11316a0e50>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/usr/lib/python3.13/unittest/mock.py:799: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x7f11316a1030>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/usr/lib/python3.13/unittest/mock.py:799: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x7f11316a1120>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
/usr/lib/python3.13/unittest/mock.py:799: ResourceWarning: unclosed database in <sqlite3.Connection object at 0x7f11316a1210>
  def __setattr__(self, name, value):
ResourceWarning: Enable tracemalloc to get the object allocation traceback
ok
test_flujo (__main__.Pruebas.test_flujo) ... ok
test_sesion (__main__.Pruebas.test_sesion) ... ok

----------------------------------------------------------------------
Ran 3 tests in 1.981s

OK

```

## Pruebas manuales pendientes
Abrir como administrador; crear obra y partidas nuevas; reutilizar recursos; retroceder y comprobar datos; revisar costos; guardar; emitir y aprobar cotización; verificar presupuesto; comprobar acceso de Gerencia; cerrar ventana y volver a iniciar sesión. Validar comunicación HTTP y apariencia en Windows.

## Limitaciones
El 75 % es un hito de integración, no una métrica de código. Las validaciones centralizadas finales se reservan para el hito 04. Los cálculos de revisión son estimaciones; no se ha realizado una auditoría completa ni pruebas visuales.
