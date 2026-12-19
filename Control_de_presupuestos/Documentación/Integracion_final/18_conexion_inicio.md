# SEFEL 3.1.6 — Estabilidad del iniciador de conexión

> Registro histórico de una revisión anterior. Para el uso actual consulte LEEME_PRIMERO.txt y 22_instalacion_y_transicion.md.

Esta variante conserva el instalador BAT, el selector, el panel gráfico del
servidor y los tres microservicios. No cambia el intérprete ni altera
la configuración del antivirus.

## Defectos corregidos

- El iniciador podía continuar esperando aunque el panel hubiera terminado.
  Ahora conserva la referencia al panel y finaliza la espera si se cierra.
- El verificador anterior acumulaba servicios que respondieron en distintos
  momentos. El iniciador verifica ahora todos los servicios en una sola ronda.
- Las respuestas se comprueban por HTTPS, con identidad del servicio,
  certificado explícito, validación del nombre y tamaño máximo de respuesta.
  Las redirecciones no cuentan como disponibilidad.
- Una configuración de cliente con formato incorrecto no impide abrir
  la ventana de conexión.

No se han cambiado las ACL, permisos, certificados, cifrado, base de datos,
autenticación ni las operaciones de negocio. El cliente no crea un servidor
local. Los servicios y el panel conservan sus rutas y procesos normales.
El script verificar_servicios.py se mantiene para diagnóstico manual.

## Validación y límites

Las pruebas comprueban el ciclo de conexión y las opciones TLS con respuestas
y procesos simulados. No ejecutan el servidor en Windows ni prueban Bitdefender.
Esta modificación no confirma la causa de la detección previa de seguridad,
ni constituye una solución certificada de esa detección. No ejecutar en una
instalación señalada o distribuir hasta resolver la alerta con el proveedor
y validar el inicio de los servicios en Windows sin excepciones.
