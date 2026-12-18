# Entrega de refinamiento — SEFEL 3.1.1

## Objetivo

Mejorar la experiencia de Administración y Gerencia y reducir riesgos operacionales
sin eliminar los módulos, base de datos, flujo guiado ni reglas de presupuesto que
ya fueron aprobados. No amplía el alcance a compras, stock o contabilidad.

## Implementación

| Área | Implementación y responsabilidad |
|---|---|
| Acceso | servidor/seguridad.py valida credenciales y concede una sesión por cuenta. El ticket de 5 minutos solo se utiliza para cambiar una contraseña temporal; nunca autoriza operaciones de negocio. |
| Contraseñas | Se conserva PBKDF2-HMAC-SHA256 con salt individual. Las claves iniciales de demostración deben cambiarse localmente; nuevas cuentas reciben una contraseña temporal y cambio obligatorio. |
| Bloqueo | Contador servidor por cuenta y origen; tercer fallo bloquea 60 segundos, mensajes genéricos con intento actual y restantes. El temporizador del cliente es informativo. |
| Sesiones | La revisión de disponibilidad prolonga el arrendamiento de 120 s, pero no el tiempo de inactividad (15 minutos). Vencimiento absoluto 8 horas; cierre revoca token. |
| Comunicación | Cheroot WSGI, TLS 1.2 o posterior, identidad de servidor por instalación, validación de CA y dirección; sin HTTP de red en el lanzador. |
| Secretos | Claves persistentes generadas en la instalación, fuera del código. Carpeta privada con ACL de Windows al crearla; los datos de producción no se distribuyen. |
| Autorización | Lista cerrada de operaciones; Administración modifica y administra, Gerencia solo lee y puede cambiar su propia clave. La revisión de identidad es del servidor. |
| Auditoría | Registro limitado a eventos de acceso, usuarios y respaldos; no incluye contraseñas ni tokens. Retención de 90 días. |
| Disponibilidad | Respaldo SQLite consistente, verificado, cifrado y publicado atómicamente; programación configurable, estado y copia previa protegida. |
| Rendimiento | Índices para consultas frecuentes y revisión incremental con triggers de transacción, sin lectura completa repetitiva de tablas. |
| Cliente | Menú persistente con cuenta, ayuda, versión y conexión; tarjetas del panel con datos reales, filtros de búsqueda conservados por sesión, ordenación de tablas, guardado protegido frente a dobles clics. |
| Validación | Validación cliente/servidor; normalización NFC, rechazo de invisibles y decimales ambiguos, foco al primer campo inválido, controles del cliente, recursos, partidas y cotizaciones. JSON sin claves duplicadas. |
| Excel | Los cinco reportes con datos numéricos y texto no ejecutable; publicación atómica y verificación de apertura. Se conservan PDF y cálculos existentes. |
| Instalación | Inicio gráfico, dependencias en venv, accesos directos de Windows opcionales, sin eliminar datos. |

## Plan de verificación de aceptación (Windows 11)

Las pruebas automatizadas ya ejecutadas se documentan en resultado_311.txt.
Esta tabla NO representa pruebas manuales ejecutadas; debe completarse después de
repetir cada caso en el equipo de evaluación.

| Caso | Acción | Resultado esperado |
|---|---|---|
| P-01 | Instalar nueva copia, crear accesos y abrir servidor | Los tres servicios se comprueban y abre la pantalla de acceso. |
| P-02 | Actualizar sobre copia de servidor.db previa | Se conservan obras, gastos, APU, cotizaciones y precios. |
| P-03 | Fallar las credenciales tres veces | Intento 1/3, 2/3, bloqueo de 60 s; ambos campos se limpian. |
| P-04 | Introducir clave inicial | Cambio obligatorio antes de usar módulos. |
| P-05 | Acceder con Administración | Acceso directo por usuario y contraseña (o cambio inicial obligatorio si corresponde). |
| P-06 | Iniciar misma cuenta simultáneamente | La segunda sesión queda rechazada. |
| P-07 | Dejar la aplicación sin interacción 15 min | Se solicita autenticación otra vez. |
| P-08 | Cliente con certificado incorrecto | No se abre la aplicación ni se acepta certificado no confiable. |
| P-09 | Admin actualiza y Gerencia consulta en otro PC | Se actualizan los datos sin habilitar escritura a Gerencia. |
| P-10 | Crear obra con asistente | Navegación por nombres y cálculo correcto hasta revisión. |
| P-11 | Escribir cantidades, monto y fechas inválidos | No se guardan; aviso y datos permanecen para corrección. |
| P-12 | Salir con formulario parcialmente editado | Confirmación para descartar. |
| P-13 | Buscar, filtrar y ordenar | Resultados correctos; búsqueda principal se conserva en navegación. |
| P-14 | Doble clic en guardar | No duplica la operación por pulsaciones repetidas. |
| P-15 | Crear, emitir y aprobar una cotización | Se generan las partidas presupuestadas sin perder valores históricos. |
| P-16 | Exportar los cinco reportes PDF/Excel | Abren y coinciden con los registros. |
| P-17 | Generar un respaldo y comprobar estado | Archivo .sefel verificado y fecha visible. |
| P-18 | Restaurar copia de prueba con servidor detenido | Datos restaurados, copia previa conservada, tokens revocados. |
| P-19 | Crear y deshabilitar una cuenta | Cambio inicial, rol correcto, sesión revocada al deshabilitar. |
| P-20 | Desconectar servidor, volver a conectar y revisar pantalla | Estado visible, no se reintenta una escritura sin consultar resultado. |
| P-21 | Revisar pantalla 1366x768 y 1920x1080, escalas 100/125/150% | No se ocultan acciones esenciales; documentar ajustes si son necesarios. |
| P-22 | Revisar registro de seguridad y ayuda | Eventos consultables únicamente por Admin; ayuda describe operaciones. |
| P-23 | Configurar respaldo automático de 1 h y esperar ciclo | Nuevo archivo verificado y fecha actualizada. |
| P-24 | Crear partida y recurso en el asistente con categoría personalizada | Un formulario agrupado; requiere campos válidos; no requiere ventanas sucesivas. |
| P-25 | Editar consumo y cancelar el APU | Se conserva el contenido anterior; aplicar actualiza costo directo. |
| P-26 | Buscar un recurso por código o nombre | Solo aparecen coincidencias; se selecciona el ID correcto. |
| P-27 | Insertar un número ambiguo o texto con caracteres invisibles | Rechazo claro sin escritura. |
| P-28 | Abrir copia de la BD de 3.1.0 | Cuentas y obras conservadas, no se solicita autenticador; contraseña inicial se mantiene si aún pendiente. |

## Mantenimiento recomendado

- Responsable de Administración: revisar respaldo y eventos de acceso diariamente.
- Responsable técnico: comprobar una restauración en entorno aislado cada mes,
  revisar espacio y permisos del servidor, resguardar claves por separado.
- Antes de actualizar: detener servicios, respaldar base y carpeta privada,
  ejecutar la suite de regresión y comprobar el flujo de aceptación.
- Mantener dependencias fijadas y revisar nuevas versiones antes de actualizar;
  verificar el certificado antes de vencimiento. Restringir la red al equipo autorizado.
- Mantener registro de defectos, cambios, pruebas y decisiones; no registrar como
  aprobada una prueba que no se haya ejecutado.

## Límites conocidos

La aplicación no es un servicio público de Internet ni está certificada. La base
activa SQLite permanece sin cifrado de disco; debe protegerse con permisos del PC,
cifrado de disco y copias seguras. La protección de claves y el comportamiento
visual requieren comprobación en Windows. Los respaldos cifrados se limitan a bases
de 512 MiB; no se realiza purga automática. La prevención de doble clic no equivale
a idempotencia universal ante interrupciones de red. Las validaciones visuales y
confirmaciones cubren formularios principales, no todos los controles posibles;
el servidor sigue siendo la barrera definitiva. La interfaz se conserva; no se
reemplaza por una plataforma web ni se reescribe la aplicación completa.

Referencias de implementación: OWASP Authentication Cheat Sheet y
Session Management Cheat Sheet; documentación de Python SSL, Cheroot WSGI y
cryptography Fernet.
