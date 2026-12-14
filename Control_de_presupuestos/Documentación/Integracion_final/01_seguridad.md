# Integración final — Hito 1 de 4 (25 %)

## Objetivo
Integrar el acceso seguro y mejorar la instalación, conservando los módulos y la documentación de la base comentada. El porcentaje representa un hito funcional, no líneas de código.

## Cambios y justificación
- `Instalar.bat`: detecta el lanzador py o python para crear el entorno virtual.
- `servidor/seguridad.py`: bloqueo por cuenta y origen, tres fallos, espera de 60 segundos, sesión única por cuenta y renovación de sesión a 120 segundos por solicitudes. Conserva hash y tokens revocables.
- `servidor/views.py`: transmite el origen de la solicitud al control de acceso. Se conserva el enrutamiento de la versión base; las operaciones nuevas se integrarán posteriormente.
- `sefel/login.py`: mensaje genérico, cuenta regresiva, limpieza de ambos campos y foco en usuario ante error.
- `servidor/settings.py`: configuración final de Django; DEBUG desactivado y clave configurable por entorno.

## Evidencia técnica
- Análisis sintáctico de todos los archivos Python: aprobado.
- Prueba aislada con copia temporal de SQLite: OK: bloqueo, expiración del bloqueo, sesión única y revocación (hash válido simulado).
- Pendientes: instalación Windows, interfaz Tkinter, HTTP real, regresión de módulos, pruebas con contraseña real. No se declara aprobación de estas pruebas.

## Limitaciones
La renovación por solicitudes no equivale a inactividad humana; HTTP sigue sin cifrado; MFA no está implementado. Los siguientes hitos incorporarán identificadores, asistente y validaciones.

## Commit sugerido
`Reforzar autenticación, sesiones e instalación de SEFEL`
