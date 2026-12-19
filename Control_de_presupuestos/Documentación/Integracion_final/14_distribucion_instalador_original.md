# SEFEL 3.1.6 — Variante con instalador original

> Registro histórico de una revisión anterior. Para el uso actual consulte LEEME_PRIMERO.txt y 22_instalacion_y_transicion.md.

> Registro histórico. La entrega actual se describe en 15_limpieza_y_apertura_316.md. Ya no se incluye el proyecto .iss ni su guía; la apertura después de Finalizar ahora es opcional.

## Alcance

Por solicitud del usuario se empaqueta el ejecutable Instalar_SEFEL.exe de
3.1.3, sin alterarlo, con el código y los módulos de negocio de 3.1.6.
No se ha recuperado ningún elemento de cuarentena.
El archivo original está fuera de Control_de_presupuestos, junto al punto
de entrada instalador.py que carga la preparación actual, mientras la
aplicación permanece en su carpeta original. Su validación contra mezclas
de ejecutables, scripts BAT y PowerShell permanece intacta.

El SHA-256 del lanzador original es:
532cf30ac8b33b7399892824553dddd83a7c54e16c6abcc6f2155ceff7b32c6f

El hash prueba identidad con la copia anterior, no determina si el archivo es
seguro. La detección original aún no se ha aclarado. No se ha ejecutado el
binario en Windows ni se lo ha firmado. Antes de usarlo se requiere revisión
de seguridad; no se deben desactivar las protecciones, crear exclusiones ni
ejecutar archivos señalados.

## Flujo

1. El ejecutable original llama al punto de entrada instalador.py externo.
2. El puente carga por una ruta explícita el instalador.py de la aplicación,
   que instala únicamente las dependencias fijadas y verifica sus hashes.
3. Si el asistente termina correctamente, se guarda una confirmación local
   ligada a la versión, ubicación y hash del lock. El marcador no se distribuye.
4. En futuras aperturas, el mismo ejecutable ofrece las opciones Servidor,
   Cliente y Respaldos. Los archivos Python de destino están definidos
   explícitamente y se usan con el intérprete del entorno instalado.
5. Se conserva el control de red, la interfaz de los módulos y las credenciales
   de 3.1.6. No se inicia automáticamente la aplicación.

No se incluyen los demás ejecutables de las versiones señaladas. El asistente
no crea accesos directos, no altera las políticas de ejecución y no deshabilita
protecciones. Las operaciones internas preexistentes del ejecutable original
no se han modificado; el puente fuente no usa shell ni ocultación de procesos.

## Verificaciones

- Copia byte a byte del ejecutable original y comprobación SHA-256.
- Comprobación de que los módulos de aplicación 3.1.6 y sefel.db son idénticos.
- 132 pruebas de la aplicación y 10 pruebas adicionales del puente:
  142 totales, en el entorno de desarrollo Linux (pruebas automatizadas,
  incluida simulación de instalación).
- Pendiente ejecución y revisión real con Bitdefender en Windows 11.
  La variante no constituye una versión aprobada de seguridad.

Se conserva la documentación del proyecto convencional Inno Setup como
referencia de la versión 3.1.6. En esta variante no se utiliza el archivo .iss
para instalar. Los archivos de pruebas del puente quedan en la raíz externa.
