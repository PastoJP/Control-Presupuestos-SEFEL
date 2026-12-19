# SEFEL 3.1.4 — Corrección de navegación y documentación

## 1. Incidencia observada

En la versión 3.1.3, el acceso Cotizaciones aparecía en el menú de Obras,
pero desaparecía al entrar en Recursos, Partidas, APU, Gastos, Comparar costos,
Presupuestos y Reportes. Presupuestos tenía además otro botón independiente.
La vista Cotizaciones no tenía el menú compartido. La causa no era la base de datos,
el acceso ni el usuario: eran listas de navegación distintas en cada pantalla.

## 2. Solución implementada

Se crea `sefel/navegacion.py` como único catálogo de los nueve módulos.
La función `crear_menu_lateral` construye las mismas opciones, en el mismo orden,
con el estilo corporativo y un botón Cerrar sesión. La función `abrir_modulo`
resuelve destinos definidos en el código mediante importación diferida y conserva
la misma ventana, usuario y rol. No recibe destinos arbitrarios desde la API.

El módulo actual se resalta y no tiene comando de reapertura, para no recargar
formularios por accidente. El mecanismo preexistente de confirmación de salida
continúa protegiendo la navegación cuando detecta datos sin guardar.

| Archivo | Cambio |
|---|---|
| sefel/navegacion.py | Catálogo, rutas, menú único, indicador de vista activa y pie de sesión. |
| sefel/main_view.py | Obras utiliza el constructor único en lugar de una lista local. |
| sefel/resources_view.py | Recursos conserva todas las opciones, incluida Cotizaciones. |
| sefel/partidas_view.py | Partidas utiliza el menú común. |
| sefel/apu_view.py | APU utiliza el menú común. |
| sefel/budget_view.py | Presupuestos utiliza el menú común y elimina el botón superior duplicado. |
| sefel/expenses_view.py | Gastos utiliza el menú común. |
| sefel/compare_view.py | Comparar costos utiliza el menú común. |
| sefel/cotizaciones_view.py | Añade el panel lateral, redistribuye los filtros en dos filas y el ancho base de tablas. |
| sefel/reportes_view.py | Reportes usa el menú común y retira los controles de navegación/sesión duplicados. |
| sefel/configuracion.py / login.py / instalador.py | Actualizan la versión visible a 3.1.4; login toma el número de la configuración. |
| probar_navegacion_314.py | Regresión del catálogo, clases reales, orden, destinos, roles y opciones duplicadas. |
| herramientas_pruebas.py | Incluye las nuevas pruebas en Verificar_SEFEL.exe. |
| Archivos de inicio, cliente, validación, BD y seguridad | Documentación de funciones especialmente relevantes, sin cambios de lógica en esta revisión. |

## 3. Flujo de navegación

1. El usuario inicia sesión y la API devuelve su rol.
2. Se abre Obras y se llama a `crear_menu_lateral(cuerpo, self, "Obras")`.
3. El usuario pulsa Cotizaciones. Se ejecuta el callback que abre su clase con
   `vista.ventana`, `vista.usuario` y `vista.rol`.
4. La nueva vista destruye los controles anteriores y construye su contenido.
   La revisión periódica anterior se cancela según el mecanismo de sincronización.
5. Se vuelve a construir el menú desde el mismo catálogo, ahora con Cotizaciones
   resaltado. El proceso se repite para cualquier otro módulo.

El botón de sesión mantiene el método de cierre existente de cada vista. Las
restricciones de Administración y Gerencia no se trasladan al menú visual:
el servidor valida el token y autoriza cada operación según su rol. Por ello, el
cambio de pantalla no otorga permisos adicionales ni vuelve a iniciar sesión.

## 4. Casos de prueba nuevos

| Código | Verificación | Resultado automatizado |
|---|---|---|
| NAV-01 | Catálogo con nueve secciones, sin repetición ni omisión. | Aprobada |
| NAV-02 | Los destinos apuntan a clases reales importables. | Aprobada |
| NAV-03 | Cada una de las nueve vistas integra el menú común. | Aprobada |
| NAV-04 | Menú, opción activa y cierre visibles en las 18 combinaciones módulo/rol mediante controles simulados. | Aprobada |
| NAV-05 | 144 rutas entre módulos (9 orígenes × 8 destinos × 2 roles) conservan ventana, usuario y rol mediante callbacks simulados. | Aprobada |
| NAV-06 | Se rechaza un destino desconocido. | Aprobada |
| NAV-07 | No se repiten los accesos Cotizaciones, Volver y Cerrar sesión en los paneles revisados. | Aprobada |

Las siete pruebas se suman a las 112 anteriores. Consulte `resultado_314.txt`.
El ensayo automatizado no sustituye una ejecución real de escritorio en Windows.
Los lanzadores .exe se conservan porque siguen apuntando a los mismos archivos
Python; no se recompilaron ni se cambió la base de datos.

## 5. Verificación manual en Windows 11

- Iniciar como Administración y recorrer los nueve módulos, en especial desde
  Reportes a Cotizaciones y desde Cotizaciones a APU, Obras o Presupuestos.
- Repetir con Gerencia: verificar el mismo menú y que no tenga acceso a escrituras.
- Confirmar que solo se resalta la sección abierta, que Cerrar sesión sigue
  disponible y que se advierte al abandonar una edición sin guardar.
- Revisar a 1366×768 y 125% de escala: tablas, filtros de Cotizaciones, botones,
  scroll y texto largo. Probar que los reportes siguen exportando PDF y Excel.
- Comprobar que los datos anteriores siguen disponibles.

## 6. Control de cambios y alcance

No se modifica el esquema de la base central, cuentas, contraseñas, certificados,
reglas de cálculo, flujo de aprobación ni operaciones autorizadas. Se conservan
los comentarios y documentación de versiones anteriores. Se añaden docstrings
explicativos a 114 funciones y una guía por componente. No se pretende comentar
cada línea literal: se documentan los bloques que aportan contexto técnico.
