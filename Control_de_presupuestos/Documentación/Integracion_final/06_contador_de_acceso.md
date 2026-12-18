# Contador visible de intentos de acceso

El servidor ya almacenaba intentos por cuenta y origen, pero la interfaz
solo presentaba el rechazo genérico. Se utilizan los contadores existentes:
la API devuelve el número efectivo de intentos, el máximo, los restantes y
los segundos de bloqueo. No indica si un usuario existe. La interfaz conserva
el contador durante los 60 segundos de bloqueo y elimina el mensaje al
concluir el plazo. Se mantiene el comportamiento de limpieza de ambos campos.

Archivos modificados: servidor/seguridad.py, sefel/cliente_api.py,
sefel/login.py, probar_estabilidad.py y probar_api.py.

Verificación: 39 pruebas satisfactorias de 46 entradas de unittest; 7 omitidas
por no disponer de Django. Se probó el contador persistente por cuenta y origen,
el bloqueo de 60 segundos, la renovación después del plazo para el mismo
usuario y origen, el reinicio por acceso correcto, la transferencia de
metadatos de error y la presentación de texto y cuenta regresiva simulando
los controles de la interfaz. La prueba HTTP con Django y la visualización real
en Windows 11 siguen pendientes. La prueba CP-012 puede repetirse para obtener
capturas nuevas de cada intento y del desbloqueo.

No se modificó la base de datos de demostración ni se añadió una migración.
