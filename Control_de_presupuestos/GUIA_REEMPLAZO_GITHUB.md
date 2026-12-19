**Inicio actual:** use SEFEL.exe. Servidor, Cliente y Respaldos se abren en ventanas gráficas y regresan al menú al cerrar. Las instrucciones antiguas de consola son solo alternativas de diagnóstico. Consulte LEEME_PRIMERO.txt.

# Control de Presupuestos — actualización del repositorio (3.1.6)

ACTUALIZACIÓN DEL MENÚ: abra SEFEL.exe para elegir Servidor, Cliente o Respaldos. Los archivos Servidor.exe y Abrir_SEFEL.exe son accesos directos que permanecen disponibles. Consulte LEEME_PRIMERO.txt.

Esta revisión conserva SEFEL 3.1.6 y reemplaza la entrada de instalación
por Instalar.bat. inicio_sefel.py coordina el asistente instalador.py y el
selector, ahora dentro de Control_de_presupuestos. No se publicaron cambios
en GitHub. Conserve .git, los datos privados y cualquier cambio del equipo.

La distribución previa fue señalada por Bitdefender. No publicar ni reinstalar
las versiones afectadas, no recuperar archivos de cuarentena y no añadirlos
a exclusiones. La nueva distribución es una candidata de revisión.

1. Verifique la limpieza del equipo y del paquete, y solicite análisis de las
   alertas. Trabaje con una copia nueva y confiable, con sus respaldos fuera del
   proyecto. No reutilice ejecutables o .venv de copias señaladas.
2. Solo tras resolver la incidencia, revise los cambios de código fuente frente
   a una copia confiable del repositorio. Conserve .git y sus cambios propios.
   Mantenga cualquier dato real, claves, .env y base central fuera de GitHub.
3. Retire del árbol de trabajo los antiguos lanzadores personalizados
   (.exe), crear_accesos.ps1 y fuentes de esos lanzadores. No copie dichos
   archivos desde cuarentena. Mantenga la base inicial de demostración separada
   de los datos reales. El código nuevo no altera el esquema de la base.
4. Consulte LEEME_ACTUALIZACION.md para instalar en una carpeta limpia y realizar
   las pruebas de Windows, Bitdefender, navegación, respaldos y conectividad.
5. Revise `git status --short`, `git diff --stat` y `git diff --check`. Seleccione
   exclusivamente los archivos de código y documentación revisados. No publique
   hasta confirmar el alcance de la incidencia y la revisión de seguridad.
6. Commit sugerido: "Revisar distribución e instalación de SEFEL 3.1.6".
   No se han realizado cambios en el repositorio remoto desde esta entrega.

Los binarios publicados previamente podrían persistir en el historial o
descargas. Si se confirma una amenaza o compromiso, coordine la retirada y
remediación con los responsables del repositorio, sin forzar cambios de historial
por cuenta propia.

En esta variante se incluyen dos ejecutables de inicio nuevos, compilados desde el código fuente; no hay proyectos Inno Setup (.iss) ni scripts PowerShell. La carpeta dist/ permanece excluida de Git. inicio_sefel.py e instalador.py son componentes funcionales distintos. La revisión de la detección continúa pendiente.

Conserve Instalar.bat, inicio_sefel.py e instalador.py en la misma carpeta.
No incluya .venv, bases reales, certificados, claves ni registros. No
reutilice los ejecutables señalados. Revise y pruebe esta variante antes de
publicarla o distribuirla. No copie sobre una instalación afectada.
