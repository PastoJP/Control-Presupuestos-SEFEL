# SEFEL 3.1.6 — Limpieza y apertura opcional

> Registro histórico de una revisión anterior. Para el uso actual consulte LEEME_PRIMERO.txt y 22_instalacion_y_transicion.md.

> Registro histórico. El ejecutable original ya no se incluye en la candidata descrita en 16_revision_arranque.md tras una detección repetida.
Fecha: 19/12/2026

## Solicitud

Eliminar los archivos de instalación sin uso y evitar abrir nuevamente el
ejecutable al completar la instalación, sin modificar la aplicación actual.

## Cambios

- Se retiran Instalar_SEFEL.iss y GUIA_COMPILAR_INSTALADOR.md. Los documentos
  históricos se conservan identificados como tales.
- Se elimina la rama de arranque desde el antiguo asistente Inno Setup.
- El asistente actual muestra la casilla «Abrir SEFEL al finalizar» únicamente
  al completar las verificaciones. Se inicia desmarcada.
- El botón Finalizar comunica la elección al puente externo. El puente
  conserva su comprobación de instalación y registra la preparación antes de
  mostrar Servidor, Cliente o Respaldos. Si no se elige abrir, se cierra.
- Cerrar la ventana con X no equivale a aceptar la apertura.
- Si hay un fallo de instalación, no se abre el selector.
- Los dos instalador.py cumplen responsabilidades distintas: interfaz de
  preparación y punto de entrada del ejecutable original.
- No se modifican los módulos de negocio, la interfaz de los demás módulos,
  la base de demostración, el esquema ni las credenciales.

## Verificación

131 pruebas automatizadas de aplicación y 14 del puente, 145 en total,
ejecutadas en el entorno de desarrollo, con simulación de controles Tkinter.
Se incluyeron éxito con y sin apertura, cierre mediante X, error y ausencia
de archivos Inno Setup obsoletos. No equivalen a una prueba gráfica Windows.

El ejecutable conserva exactamente el SHA-256 de 3.1.3:
532cf30ac8b33b7399892824553dddd83a7c54e16c6abcc6f2155ceff7b32c6f

Continúa pendiente la revisión de la detección anterior de Bitdefender y
la prueba manual en Windows 11. No se deben ejecutar archivos señalados.
No se incluyen credenciales privadas o base central real.

## Pruebas manuales pendientes

Tras resolver la incidencia de seguridad, probar en un equipo Windows limpio:
1. Instalar y comprobar que la casilla aparece solo tras el éxito.
2. Marcar y finalizar: aparece inmediatamente el selector.
3. En una instalación de prueba nueva, dejar desmarcada y finalizar: se cierra.
4. Volver a abrir el ejecutable: aparece el selector.
5. Verificar Servidor, Cliente y Respaldos; comprobar la conectividad.
