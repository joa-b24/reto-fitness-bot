# Transición de FitQuest a producción

**17 de diciembre de 2026 · Autorizadas la preparación 11A y conciliación privada 11B.** La versión vigente continúa en Sheets. El ensayo de hábitos se ejecuta en una base temporal. Nunca dirigir scripts de demo, semillas, roles de desarrollo, usuarios ficticios ni la copia temporal a producción.

## Qué puedes ejecutar hoy

La rama de revisión es `fitquest/etapas-11a-11b`. Los comandos se ejecutan desde la raíz en PowerShell. Si ya trabajas en esta rama no hace falta cambiar de directorio ni descargar otra copia.

~~~powershell
git status --short --branch
git log -5 --oneline
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B tests/demo_db.py --extended
~~~

Abre http://127.0.0.1:8083 con una cuenta ficticia. Usa el proyecto **fitquest-dev**, su clave publicable, Session pooler, ruta al certificado CA y contraseña del rol de la app. Cierra con Ctrl+C. El proceso compila la interfaz y sirve tanto la web como la API. No vuelvas a ejecutar los lotes de etapas anteriores. Para otra máquina, prepara primero el entorno descrito en [TESTING](TESTING.md), instala también requirements-dev-db.txt y ejecuta `npm ci` dentro de frontend.

Para 75 Hard, 8083 conserva los ejemplos mientras falte configuración de base de datos. Si se aprueba habilitar lectura individual en desarrollo, revisar y aplicar una sola vez `scripts/dev_hard75_access.sql` en el editor SQL de **fitquest-dev**. No inserta configuraciones ni modifica registros. La instalación de Discord es independiente.

### Regresión sin datos reales

Usa Python de .venv, Node, Chrome y PostgreSQL 17 con las utilidades de servidor y cliente en PATH. Ejecuta una línea cada vez y detente ante un error. Los clústeres son locales y descartables.

~~~powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests
node --test tests/hard75.test.mjs tests/lab.test.mjs
.\.venv\Scripts\python.exe -B tests/check_sql.py --storage
.\.venv\Scripts\python.exe -B tests/check_sql.py --history-fixture
.\.venv\Scripts\python.exe -B tests/check_lab.py --remote-ui
.\.venv\Scripts\python.exe -B tests/check_lab.py --remote-ui --narrow
~~~

`--remote-ui` reproduce la interfaz de 8083 con autenticación local. No apunta a Supabase. Exige T-14 correcto, segunda importación con cero altas, restauración sin diferencias inexplicadas y ambos recorridos de Chrome correctos.

### Discord opcional en desarrollo

El permiso de desarrollar el adaptador cubrió los ensayos con dobles. La instalación remota y las entregas siguen pendientes. No utilices el token de 1.0 ni su servidor para este ensayo. Cada comando siguiente se ejecuta por separado en el entorno autorizado.

1. Autoriza instalar el esquema de Discord **solo en fitquest-dev**. Verifica que siguen las cuatro cuentas ficticias y que el esquema ampliado funciona. El instalador crea el rol y las reservas en transacción. Solicita la contraseña de instalación y otra nueva para el proceso. Guarda las claves en un gestor privado.

   `.\.venv\Scripts\python.exe -B scripts/discord_dev.py --install`

2. Si autorizas poblar un catálogo ficticio para los sorteos, utiliza `.\.venv\Scripts\python.exe -B scripts/discord_dev.py --sample`. Requiere el bingo activo con 16 casillas, sin catálogo personalizado previo. Omítelo si ya existe un catálogo. No cargar ejemplos en producción.
3. Ejecuta `.\.venv\Scripts\python.exe -B scripts/discord_dev.py` para comprobar ambas conexiones sin abrir Discord. Si el catálogo es insuficiente, resuélvelo antes de encender los horarios. Reinicia 8083 y verifica la sección Discord en Perfil → Configuración con la cuenta titular.
4. Prepara un bot exclusivo de pruebas con lectura del contenido de mensajes habilitada, un servidor privado, canales de retos, sistema y registro, permisos para ver los canales, enviar mensajes y adjuntar imágenes. Habilita los mensajes privados para las participantes de ensayo. Ten disponibles los identificadores del servidor y de los tres canales.
5. **Solo tras autorizar envíos reales al servidor de pruebas**, abre otra terminal y ejecuta `.\.venv\Scripts\python.exe -B scripts/discord_dev.py --connect`. Pide el token localmente. Inicia comandos y tareas conjuntamente. Mantén una sola instancia y no arranques bot.py.
6. Envía `!vincular` por privado, canjea el código en menos de cinco minutos y activa los avisos que quieras recibir. Comprueba el rechazo de un segundo canje, visita otra cuenta y comprueba el aislamiento. Prueba `!stats`, `!ranking`, una corrección con fecha, una sesión y comida próximas, una cancelación y un reinicio. Verifica un aviso por evento y ninguno tras desactivar. Un bingo requiere cuatro números en línea de 1 a 16 por filas o confirmación en Más.
7. Cierra con Ctrl+C. Si una entrega quedó incierta, revisa su destino antes de reenviar. Las reservas pendientes tienen finished_at nulo en discord_runs o delivered_at nulo en notification_deliveries. No elimines reservas para forzar reintentos. Puedes pausar el proceso sin afectar el registro web.

## Autorizaciones para la migración definitiva

| Punto de control | Qué aprueba la administradora | Condición para continuar |
|---|---|---|
| A · Preparación 11A | Construir migraciones, importador y servidor de producción, probarlos con datos ficticios | Código revisado, simulacro reproducible y salidas de error ensayadas |
| B · Conciliación privada 11B | Lectura de las hojas y archivos reales que se especifiquen y ensayo temporal aislado | Mapa de identidades validado y excepciones documentadas sin datos personales en Git |
| C · Infraestructura 11C | Configurar exclusivamente el proyecto fitquest, Auth, roles, almacenamiento, copias y alojamiento acordado | Verificar destino, acceso limitado, presupuesto y restauración |
| D · Corte 11D | Congelar escrituras, importar datos reales y validar en privado | Repetición sin altas y conciliación firmada. Decidir avanzar o revertir |
| E · Activación 11E | Publicar la web y habilitar por separado el bot y sus entregas reales | Una sola fuente de escritura y una sola instancia de tareas |

El permiso de un paso no da por aprobado el siguiente. La validación en fitquest-dev no sustituye una copia restaurada de producción. Mantén fuera del repositorio los identificadores reales, archivos exportados, credenciales y registros de ejecución.

## Revisión local de 11A y 11B

Desde la raíz, con los mismos requisitos de la regresión. El candidato se compila aparte de 1.0.

~~~powershell
npm.cmd --prefix frontend run build:release
.\.venv\Scripts\python.exe -B tests/check_sql.py --release --browser
.\.venv\Scripts\python.exe -B tests/check_sql.py --release --preview
~~~

Abrir http://127.0.0.1:8084 en Chrome. Usar alias0 para administración o alias1 para participante con el código temporal de la terminal. Probar cambio de cuenta, Perfil, objetivos nutricionales, Registro, Más y cierre. Ctrl+C descarta la base. Solo datos ficticios. No publicar este puerto ni usar credenciales reales. 8083 conserva los avisos de desarrollo.

Para repetir la conciliación autorizada en un equipo privado con espacio temporal protegido, usar el siguiente comando. No usar en CI.

~~~powershell
.\.venv\Scripts\python.exe -B tests/check_sql.py --release-history
~~~

Se usa Sheets en lectura, identidades locales sustitutas, PostgreSQL temporal y una segunda base para restaurar. El proceso muestra conteos, omite las descargas enlazadas y elimina la carpeta temporal al salir normalmente. Las excepciones de [T-15](TESTING.md#ensayo-11) impiden dar por validado el corte.

## 11C reservada a la administradora

Esperar autorización de infraestructura. Nunca usar instaladores de desarrollo en fitquest.

1. Confirmar proyecto, versión, btree_gist en extensions, ausencia de esquema fitquest y roles previos, Auth por invitación, copias recuperables y costes. Mantener fitquest fuera de los esquemas expuestos a la API pública.
2. Invitar a las participantes y verificar los correos y UUID. Preparar un archivo JSON UTF-8 privado fuera del repositorio. Cada clave es un alias público único de 1 a 32 caracteres que comienza por letra y solo admite letras ASCII minúsculas, números y guion bajo. Su valor es un objeto con uid, email en minúsculas y legacy con la cuenta exacta de Sheets. Nunca incluir contraseñas.
3. Apuntar FQ_DIRECTORY al archivo de cuentas históricas y añadir --private-map al ensayo --release-history. Verifica formato, unicidad y cobertura contra el origen. Confirmar por separado el mapa contra Auth.
4. Revisar el SQL generado con el comando siguiente. Solo imprime el lote 001–005. No aplicarlo hasta confirmar el destino y disponer de respaldo. Los roles fq_app y fq_discord nacen sin LOGIN. Habilitarlos con claves independientes por canal privado al activar cada servicio. Separar el rol de instalación. Crear perfiles por UUID con display_name igual al alias y rol explícito. Revisar altas, fechas y franjas de release/006_calendar.sql antes de ejecutarlo una sola vez en transacción tras los perfiles.

~~~powershell
.\.venv\Scripts\python.exe -B scripts/prepare_release.py
~~~

5. Elegir alojamiento con HTTPS, proceso WSGI único, host y esquema verificados y volumen privado persistente para fotos con copia cifrada independiente. Configurar de forma privada FQ_ORIGIN (URL HTTPS sin barra final), FQ_REF, FQ_DB_HOST (directo o Session pooler), FQ_CA, FQ_DB_PASSWORD del rol web, FQ_PUBLISHABLE_KEY, FQ_DIRECTORY y FQ_PHOTOS. Evitar registrar consultas, cuerpos o cabeceras.
6. Tras aprobar la importación y el alojamiento, configurar la fábrica WSGI backend.release:create() y validar GET /healthz, sesiones, aislamiento y edición. Ensayar los comandos de arranque, pausa y recuperación del alojamiento elegido. Nunca publicar el servidor de pruebas.

Antes de 11D faltan el cargador para destino autorizado, la prueba con copia congelada, las excepciones resueltas y aprobación del diferencial. El importador actual solo admite el clúster temporal. Ante fallo previo al commit del esquema usar rollback. Después del commit verificar una restauración en un destino aislado sin borrar el esquema.

## Repetir el ensayo desde PowerShell

Desde la raíz, con PostgreSQL 17 y sus utilidades disponibles, entorno virtual de desarrollo y acceso de lectura a la fuente configurado localmente, ejecutar `.\.venv\Scripts\python.exe -B tests/check_sql.py --sample`. El proceso utiliza una muestra de las primeras 500 filas, compara registros y puntos, repite, altera una copia en memoria para comprobar detección de cambios, restaura en otra base y elimina el directorio temporal. No produce un archivo para subir. La identidad por orden de aparición solo vale dentro de este ensayo.

Para ampliar los hábitos numéricos sin cambiar la muestra, sustituir `--sample` por `--sample-habits`. El proceso distingue puntos ausentes de cero y aparta las claves repetidas. Excluye fotos y medidas de Salud.

## Ensayo histórico de T-06

Ejecutar `.\.venv\Scripts\python.exe -B tests/check_sql.py --history-fixture` para la variante sintética. La variante --history usa lectura autorizada del historial en Sheets y una base local temporal. Solo se comparan las cinco hojas indicadas en [arquitectura](ARCHITECTURE.md). El ensayo aplica D-52 y verifica los totales depurados en el destino y tras restaurar. No permite elegir una base remota ni genera una exportación reutilizable.

## Antes de tocar producción

1. Completar el importador integral, validar el mapa privado de cuenta antigua a UUID de Auth y cerrar diferencias. Identificar por clave estable cada hecho y cada movimiento independiente. Conservar el original de los agregados que no permitan reconstrucción. Resolver las claves duplicadas comparando historial y puntuación acumulada. Evitar sumar a la vez detalle y totales. Aplicar D-09 sin reasignar premios y D-55 sin otorgar bonos retroactivos.
2. Revalidar esquema, acceso a fotos e integración del bot en la infraestructura elegida. Los cuatro archivos base solos son insuficientes.
3. Ejecutar regresión, aislamiento de dos usuarios, paridad web y bot, restauración completa y reaplicación de escrituras posteriores a la copia. No iniciar el corte con diferencias críticas.

## Ventana de corte reservada a la administradora

1. Confirmar el proyecto de producción en Connect, verificar el identificador por un segundo medio y usar exclusivamente su conexión TLS verificada. Separar las credenciales de instalación y ejecución. Comprobar Auth, extensión btree_gist en extensions, versión y estado previo del esquema. Si ya hay datos, detener la instalación inicial y preparar una actualización incremental.
2. Pausar escrituras de web, bot y tareas. Registrar la hora y conservar una exportación privada de todas las hojas, referencias de archivos y copia recuperable del destino. Comprobar la restauración antes de continuar.
3. Aplicar la versión de migraciones de producción ya ensayada en transacción. Crear o invitar cuentas individuales, confirmar sus UUID, cargar perfiles y temporadas con participantes. Verificar acceso denegado a identidades anónimas, inactivas y cruzadas.
4. Simular con la exportación congelada. Importar por lotes trazables en orden de dependencia, repetir y exigir cero nuevas filas. Conciliar por perfil, fecha, origen y temporada los hábitos, mediciones, planes, sesiones, movimientos, resultados, logros, rachas, premios, castigos, fotos y referencias. Comparar los seis bimestres y su suma anual. Documentar exclusiones aprobadas.
5. Probar lectura, escritura y corrección desde la versión de producción con el rol limitado. Cambiar una sola vez web y bot al mismo destino. Habilitar una única instancia de tareas al final. Revisar errores, totales y envíos duplicados. Conservar Sheets congelado durante la revisión.

## Orden de arranque en el corte

1. Mantén cerrado el acceso de participantes y desactivadas las tareas. Verifica copia restaurable, versión del código, huella del destino y hora del último cambio del origen. Comprueba que el origen está congelado.
2. Tras la importación conciliada, levanta solo la web y API del candidato validado en 11A. Comprueba estado sin datos sensibles, login y renovación, rutas privadas y ausencia de credenciales en el navegador. Verifica con dos cuentas que ninguna ve mediciones, notas o fotos de la otra.
3. Compara una semana cerrada y otra en curso, seis bimestres y anual. Revisa que los desbloqueos anteriores no conceden puntos nuevos. Verifica una corrección controlada y su reversión. La última captura válida debe prevalecer y el premio previo conservarse.
4. Abre el acceso gradualmente. Verifica Perfil, Plan, Registro, Metas, imágenes, tiempos de respuesta y errores. Si hay una discrepancia crítica, suspende escrituras y ejecuta la reversión.
5. Con permiso de envíos, inicia el bot de producción con vínculos y destinos revisados. Asegura que el bot anterior está detenido. Verifica consentimiento, una notificación programada, una cancelada, una reanudación sin repetición y la siguiente ejecución de cierre. Supervisa el primer día y el primer cambio de semana y conserva la copia del origen.

## Reversión

Antes de aceptar escrituras nuevas, detener el servidor nuevo y volver al anterior con su configuración original. Después de aceptar escrituras, congelar ambos canales, respaldar el destino y conciliar el diferencial desde el corte antes de reabrir Sheets o restaurar una versión compatible. No sobrescribir operaciones nuevas con una copia anterior.
