# Revisión 3.1.6: instalación y transición de pantallas

> Registro histórico de la revisión con inicio BAT. Para el inicio EXE actual consulte LEEME_PRIMERO.txt y herramientas/COMPILAR.md.

## Instalar, confirmar y cerrar

El asistente mantiene el proceso de instalación verificado original.
Una vez verificado el entorno y registrada la preparación, muestra
«SEFEL instalado correctamente», 100 % y un único botón Cerrar.
La X tiene el mismo efecto. Si falla una etapa, no informa éxito
y permite reintentar. No inicia automáticamente SEFEL.

El doble clic en Servidor.bat y Abrir_SEFEL.bat mantiene el arranque
local de Inicio_Simple. Se conserva el selector para la red y los
respaldos mediante el comando `.\Abrir_SEFEL.bat opciones` desde
PowerShell en la carpeta de aplicación. Se retiraron los scripts
servidor_panel.py y verificar_servicios.py, sustituidos anteriormente
por el supervisor directo y conexion_inicio.py.

## Navegación de escritorio

Anteriormente cada vista eliminaba los controles de la ventana antes
de crear la nueva vista. Las consultas y la distribución de controles
podían dejar un fondo vacío visible durante el cambio.

Ahora sefel/transicion.py crea un marco por módulo, construye sus
controles y carga datos iniciales, lo posiciona detrás de la vista
anterior, calcula la geometría, lo eleva y retira la vista anterior.
No usa animaciones, hilos gráficos ni pausas artificiales. El menú
superior se conserva durante la misma sesión. El nuevo marco identifica
la sincronización de la vista; al destruir el anterior, se cancela
su temporizador. Si la construcción falla, se conserva la vista anterior.

Se mantienen los nueve módulos, los roles, las comprobaciones de
salida, la identidad de sesión, el arranque local y la lógica de negocio.
No se alteran el supervisor, las claves, las ACL ni los datos.

## Verificación

Las regresiones automatizadas verifican orden de creación y retiro,
conservación de la vista anterior al fallar, menú superior, instalación,
cierre, ausencia de apertura automática, marcador de preparación y
navegación de las nueve secciones. El detalle está en resultado_transicion.txt.

Prueba manual pendiente en Windows:
- Instalar con el entorno limpio: confirmar mensaje, 100 % y Cerrar.
- Volver a abrir el instalador: comprobar que no reinstala ni abre SEFEL.
- Ejecutar Servidor.bat y Abrir_SEFEL.bat; iniciar sesión.
- Alternar Obras, Presupuestos, Cotizaciones y los otros módulos, incluso
  durante la máxima resolución y después de cambiar el tamaño de ventana.
- Revisar que no aparezca el fondo vacío, que se mantengan los datos y
  que el menú conserve las opciones correctas para cada rol.
- Comprobar que el selector avanzado y los respaldos sigan disponibles.
