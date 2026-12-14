# Hito 02 — Identificadores y gestión de datos (50 % acumulado)

## Objetivo
Integrar el segundo bloque de la versión final sobre el hito 01, conservando autenticación y documentación histórica.

## Cambios y justificación
- Migración de códigos de registro OBR, REC, PAR, PRE, COT y GAS y código APU asociado a la partida. Índices únicos y disparadores SQLite asignan códigos a registros nuevos; se conservan las claves internas y registros anteriores.
- Recursos y partidas: generación automática de código comercial mediante transacción de escritura; formularios de código de solo lectura.
- Categorías personalizadas: migración de la restricción de recursos, conservando filas, índices y relaciones. Se admiten categorías no vacías de hasta 100 caracteres.
- Exposición de obtener_codigos mediante la API de gestión y permisos de lectura existentes.
- Preparación de migraciones durante el inicio del servidor.
- Ajustes de visualización de códigos en APU, presupuestos y cotizaciones.

## Archivos del hito
- `sefel/database.py`
- `sefel/resources_view.py`
- `sefel/partidas_view.py`
- `sefel/apu_view.py`
- `sefel/cotizaciones_view.py`
- `sefel/budget_view.py`
- `sefel/identificadores.py`
- `sefel/migracion_guiada.py`
- `iniciar_servidor.py`
- `servidor/operaciones.py`
- `servidor/views.py`
- `prueba_hito_02.py`

## Evidencia reproducible
Ejecutar `py prueba_hito_02.py` desde la carpeta del proyecto. La prueba utiliza una copia temporal de sefel.db.

```text
Migraciones repetibles: OK
Codigos, categorias personalizadas e integridad: OK
```

Se verificó además la sintaxis Python. Pendientes: interfaz Windows, API HTTP real, concurrencia y regresión completa. Los códigos de registro y los códigos comerciales históricos pueden diferir; no se afirma que todos los códigos se visualicen en todos los módulos. El asistente y la validación centralizada se reservan para hitos posteriores. El 50 % representa un hito de integración, no cobertura de código ni pruebas.
