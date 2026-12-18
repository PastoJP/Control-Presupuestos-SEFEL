# SEFEL 3.1.2 — Correcciones y aceptación

## Incidencia informada
El cliente mostró el aviso genérico de error en Reportes al estar desplegado
el selector de formato e indicó que también ocurrió en otros módulos.
No se recibió la traza del equipo Windows; se identificó una causa comprobable
en el código común de sincronización. Tkinter.grab_current() convierte la
ruta Tcl en un objeto Python y puede lanzar KeyError si se trata del popdown
creado internamente por ttk.Combobox. La versión anterior dejaba de programar
el siguiente ciclo si ocurría una excepción no prevista.

## Cambios
- interfaz_profesional.py: consulta de captura en Tcl sin convertir el popdown
  a objeto Python; detección segura de ventanas y recorrido de hijos.
- sincronizacion.py: se difiere el refresco mientras haya un modal/captura;
  se reintentan fallos automáticos y no se abandona la revisión de sesión.
- reportes_view.py: se cubren la preparación, diálogo y escritura de ambos
  formatos; se describen fallos de dependencia, permisos y destino.
- seguridad.py: migración única de los indicadores de cambio obligatorio;
  no se altera el hash ni el salt. Las cuentas nuevas y restablecidas mantienen
  su contraseña sin cambio al siguiente acceso. Se rechazan tickets antiguos.
  Las contraseñas demo débiles se admiten solo en el servidor local.
- login.py: no solicita una nueva contraseña; ante servidor antiguo solicita
  actualizarlo. Se conserva la limpieza de campos, contador y bloqueo.
- Menú: cambio voluntario y restablecimiento administrativo, sin caducidad
  automática de contraseña. No debe sustituirse servidor.db al actualizar.

## Pruebas manuales pendientes (Windows 11)
| Prueba | Resultado esperado |
|---|---|
| Desplegar PDF/Excel durante 5-10 segundos | No aparece aviso ni desaparece la sesión; seleccionar y cerrar normalmente. |
| Abrir listas de Recursos, APU, Gastos y cotizaciones | No se recarga el formulario mientras el selector está abierto. |
| Cerrar un selector y modificar información desde otro equipo | La vista vuelve a sincronizarse. |
| Guardar cada uno de los cinco tipos de reporte en PDF y Excel | El archivo se genera y abre correctamente. |
| Exportar sobre un archivo abierto en Excel | Se informa que debe cerrar el archivo; no se confirma un guardado fallido. |
| Ingresar con la clave habitual después de actualizar y reiniciar | Se mantiene la clave; no se exige cambiarla. |
| Crear una cuenta con clave segura y entrar dos veces | La misma clave permite ambas sesiones consecutivas. |
| Intentar abrir la misma cuenta en dos equipos y fallar credenciales tres veces | Se conservan sesión única, contador y bloqueo real de 60 segundos. |

Las pruebas realizadas con mocks reproducen el comportamiento de la captura
Tcl y los errores de recarga sin acceder a una pantalla Windows. Las pruebas
de exportación usan escritores reales y respuestas de API representativas.
El registro de la incidencia original sigue siendo necesario si reaparece.
