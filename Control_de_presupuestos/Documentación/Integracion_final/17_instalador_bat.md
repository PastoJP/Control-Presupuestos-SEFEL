# SEFEL 3.1.6 — Instalación con BAT

> Registro histórico de una revisión anterior. Para el uso actual consulte LEEME_PRIMERO.txt y 22_instalacion_y_transicion.md.
Fecha: 19/12/2026

Se cambia únicamente la entrada de instalación de la última revisión, para
permitir doble clic sin compilar un EXE ni usar manualmente la terminal.

| Archivo | Responsabilidad |
|---|---|
| Instalar.bat | Abre el punto de entrada con Python oficial, resuelve su carpeta y muestra un error si faltan archivos o Python. |
| inicio_sefel.py | Reutiliza el asistente y el selector anteriores, registra la preparación y evita reinstalar al abrir de nuevo. |
| instalador.py | Admite el BAT de esta entrega, conserva el rechazo a lanzadores antiguos y adapta instrucciones a la nueva entrada. |
| probar_instalador_bat.py | Comprueba rutas, archivos admitidos, marca, selector y tratamiento de fallos. |

Los módulos de negocio, la base de demostración, las dependencias fijadas
y las correcciones de arranque previas son iguales a la revisión anterior.
No se crean accesos directos, no se modifica el antivirus ni se incluyen
binarios propios, ISS o PowerShell. Los procedimientos históricos se
conservan como registro, no como instrucciones vigentes.

Esta revisión es candidata: las comprobaciones automatizadas simulan
interacciones y no ejecutan cmd.exe ni los servicios en Windows. No
establecen que las alertas anteriores sean falsos positivos. Para una
entrega a usuarios finales, se requiere revisión de la detección, pruebas
reales de instalación y conexión, y verificación de los respaldos.
El detalle de regresión figura en resultado_instalador_bat.txt.
