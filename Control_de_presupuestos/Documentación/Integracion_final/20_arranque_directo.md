# SEFEL 3.1.6 — Arranque directo de la 3.1.2

> Registro histórico de una revisión anterior. Para el uso actual consulte LEEME_PRIMERO.txt y 22_instalacion_y_transicion.md.

El usuario solicita recuperar el inicio del servidor de la versión anterior,
sin perder los avances. Se tomó como referencia SEFEL 3.1.2, disponible
en el historial de desarrollo.

## Diseño vigente

Instalar.bat → asistente/selector → conexión gráfica → iniciar_servidor.py
en consola visible → tres microservicios.

- El supervisor se abre directamente en una consola normal de Windows,
  usando el intérprete de consola del mismo entorno virtual. No se modifica
  ningún control de Windows o Bitdefender.
- Se conserva el esquema de supervisión, bloqueo de instancias y cierre
  acotado. Ctrl+C solicita el cierre; no cerrar a la fuerza.
- Se conserva la verificación estricta de permisos privados (revisión 19)
  antes de preparar la base, la identidad TLS y las claves. Una interrupción
  de permisos detiene el arranque; no se relanza automáticamente.
- El cliente jamás inicia un servidor local. Se mantienen las tres
  verificaciones HTTPS conjuntas.
- La ventana de instalación, selección de modo y módulos de negocio son
  los de 3.1.6. servidor_panel.py permanece como referencia histórica,
  fuera del flujo vigente.
- Las referencias a panel gráfico en documentos de versiones anteriores
  son históricas.

## Validación y limitaciones

Las regresiones simulan la creación del proceso, el uso de consola,
la verificación de permisos y las respuestas de los servicios.
No se han realizado pruebas de Windows ni análisis de Bitdefender aquí.
La detección del 19/12/2026 sigue pendiente. No distribuir ni ejecutar
en instalaciones señaladas hasta esclarecerla y completar la validación
de seguridad; no reutilizar elementos de cuarentena ni excluir procesos.

Referencia: https://docs.python.org/3/library/subprocess.html
