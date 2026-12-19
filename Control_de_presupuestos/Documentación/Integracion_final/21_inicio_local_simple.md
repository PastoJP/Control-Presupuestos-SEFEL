# Inicio local simple de la versión 3.1.6

## Uso

1. Instalar.bat: asistente existente con dependencias verificadas.
2. Servidor.bat: llamada directa a inicio_local.py servidor.
3. Abrir_SEFEL.bat: llamada directa a inicio_local.py cliente.

El servidor utiliza el supervisor existente en la misma consola del BAT.
El cliente comprueba los tres servicios por HTTPS y, si están disponibles,
invoca app.main en el mismo intérprete. No abre el selector, no requiere
IP ni inicia servicios por su cuenta. No cambia la arquitectura de
microservicios, las bases, la interfaz de acceso ni los controles de seguridad.

La entrada local selecciona explícitamente la base servidor.db y las
claves .sefel-private de la carpeta actual. No usa ubicaciones externas
personalizadas; para una instalación configurada de otra manera utilice
el flujo avanzado, tras revisar sus datos. La entrada de red se conserva
en el selector, accesible por Instalar.bat si la instalación está preparada.

## Verificación

- Se comprueba el acceso real al código fuente del servidor durante la
  instalación y antes de iniciar el supervisor local.
- La conexión falla de forma controlada si no se comprueban los estados
  HTTPS de los tres servicios, sin confiar en certificados desconocidos.
- No se eliminan archivos ni se relajan permisos tras un fallo.
- Pruebas automatizadas: probar_inicio_local.py.
- Los controles de Windows se conservan. Las pruebas simuladas no
  verifican el comportamiento real de Bitdefender ni el arranque Windows.
