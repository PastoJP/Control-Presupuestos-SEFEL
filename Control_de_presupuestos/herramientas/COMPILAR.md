# Lanzadores de inicio de SEFEL 3.1.6

Compilados con Zig 0.15.2, objetivo x86_64-windows-gnu, sin empaquetadores,
ofuscación, comandos de shell, descargas en ejecución ni dependencia de Zig
en el equipo del usuario. Los archivos Python permanecen visibles y editables.

Desde Control_de_presupuestos, con Zig instalado:

```
zig cc -target x86_64-windows-gnu -O2 -Wall -Wextra -Werror -DMODO_SERVIDOR=1 -municode herramientas/inicio_windows.c -o Servidor.exe -Wl,--subsystem,console
zig cc -target x86_64-windows-gnu -O2 -Wall -Wextra -Werror -DMODO_SERVIDOR=0 -municode herramientas/inicio_windows.c -o Abrir_SEFEL.exe -Wl,--subsystem,console
```

Ambos ejecutan el intérprete de .venv y los mismos scripts y argumentos
de la revisión previa, en una consola visible. No instalan dependencias.
Instalar.bat sigue siendo el asistente gráfico original.

Los binarios no tienen firma comercial. La compilación cruzada y las
verificaciones estáticas no sustituyen una prueba real en Windows.

## Entrada gráfica del menú

```
zig cc -target x86_64-windows-gnu -O2 -Wall -Wextra -Werror -municode herramientas/menu_windows.c -o SEFEL.exe -Wl,--subsystem,windows
```

SEFEL.exe abre inicio_menu.py con pythonw.exe del entorno instalado.
El menú llama a las entradas existentes y no arranca servicios hasta
una elección del usuario. El servidor y los respaldos mantienen
consolas visibles. Los otros EXE se conservan byte por byte.
