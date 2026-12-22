# Transición de FitQuest a producción

**Actualización D-87.** El destino actual ya recibió 008 y 009. No repetir el corte ni el reinicio. En instalaciones nuevas aplicar también `release/008_preferences.sql` después de 007 antes de iniciar esta versión. Excluir 009, que archiva logros existentes.

**22 de diciembre de 2026** · [Guía completa desde la pausa hasta la publicación web](CORTE.md). Corte realizado y restauración confirmada (T-28). Continuar en el paso 4 sin repetir la importación.

**22 de diciembre de 2026 · Autorizadas 11A, 11B, infraestructura 11C y ejecución condicionada de 11D y 11E según D-80.** La versión vigente continúa en Sheets. El ensayo de hábitos se ejecuta en una base temporal. Nunca dirigir scripts de demo, semillas, roles de desarrollo, usuarios ficticios ni la copia temporal a producción.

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

Se usa Sheets en lectura, identidades locales sustitutas y PostgreSQL temporal. El proceso prueba el corte en otra base, compara resultados y restaura una copia independiente. Sin --media se omiten las descargas. Al salir normalmente se elimina la carpeta temporal. [Resultados y excepciones](TESTING.md#conciliacion-11b).

Para ensayar también la copia de las fotos y de Visión, ejecutar en el equipo privado con los enlaces de origen autorizados. No conserva archivos migrados al salir.

~~~powershell
.\.venv\Scripts\python.exe -B tests/check_sql.py --release-history --media
.\.venv\Scripts\python.exe -B -m scripts.check_deployment
~~~

El segundo comando comprueba el cliente compilado sin conectar servicios. La prueba --release --browser también incluye un sondeo WSGI local con identidades ficticias. Ningún comando de ensayo cambia el destino de producción.

## 11C reservada a la administradora

Infraestructura autorizada por D-72. Sin corte ni publicación. Nunca usar instaladores de desarrollo en fitquest.

### Comprobaciones en el panel de fitquest

El proyecto ya existe en [Free](https://supabase.com/pricing) según D-71. Revisar Usage, el riesgo de pausa por inactividad y la restauración de exportaciones externas antes del corte. No crear otro proyecto.

- En Authentication → Sign In / Providers desactivar [Allow new users to sign up](https://supabase.com/docs/guides/auth/general-configuration) y el acceso anónimo. Mantener Email activo. Comprobar [Site URL](https://supabase.com/docs/guides/auth/redirect-urls) con destino HTTPS operativo. El modo manual de D-77 no envía correos.
- En Integrations → Data API → Settings revisar [Exposed schemas](https://supabase.com/docs/guides/api/using-custom-schemas) antes y después de instalar. Debe faltar fitquest.
- En Database → Backups verificar fecha, retención y [restauración](https://supabase.com/docs/guides/platform/backups) en un entorno aislado. En Free preparar exportaciones privadas externas. Incluir los objetos privados en la copia externa. Revisar [facturación](https://supabase.com/docs/guides/platform/billing-on-supabase) de la organización, cómputo de ambos proyectos, uso y extras.
- Para el paso 2 usar la utilidad privada de invitación descrita abajo y comprobar las cuentas en [Authentication → Users](https://supabase.com/docs/guides/auth/users). Buscar cada correo en Users, copiar su UID y contrastar el campo legacy con la primera columna de Datos en Sheets. Una entrada por cuenta. El ensayo valida la cobertura del origen sin comprobar el par correo y UID en Auth real.

### Preparar las cuentas antes de publicar

En PowerShell privado desde la raíz, ejecutar una sola vez por grupo de altas nuevas.

~~~powershell
.\.venv\Scripts\python.exe -B -m scripts.auth_link --prepare
~~~

Comprobar la referencia de fitquest, introducir localmente la clave secreta del proyecto y escribir cada correo dos veces. Responder SI para continuar o pulsar Enter al terminar. Se crean cuentas sin confirmar, sin asignar rol en FitQuest ni generar enlaces. Cada alta es independiente. Ante un error consultar Authentication → Users y repetir solo las que falten. Validar los UUID y la correspondencia histórica antes de crear perfiles. Reservar --invite para cuando la web 2.0 esté operativa.

### Generar un enlace privado para recuperar el acceso

Con FitQuest 2.0 en HTTPS y perfiles activos, abrir PowerShell en la raíz en el equipo privado de administración. Verificar primero la identidad de la solicitante por un canal conocido. El enlace da acceso al cambio de contraseña. No compartirlo con terceras personas ni generar enlaces para probar en cuentas reales.

~~~powershell
.\.venv\Scripts\python.exe -B -m scripts.auth_link
~~~

1. Si faltan las variables, introducir la referencia del proyecto fitquest (FQ_REF), el origen HTTPS de 2.0 sin ruta (FQ_ORIGIN) y la ruta al JSON privado (FQ_DIRECTORY). Confirmar el sitio. No apuntar al servicio de 1.0.
2. Escribir el alias de la cuenta. Introducir en el indicador oculto una clave secreta de [Supabase API Keys](https://supabase.com/docs/guides/api/api-keys) exclusiva del equipo de administración. No usar la contraseña de base de datos. Nunca poner esta clave en comandos, Git, Render ni en la aplicación web.
3. El script pide a [Auth un enlace de recuperación](https://supabase.com/docs/reference/javascript/auth-admin-generatelink), valida la cuenta y copia el enlace de FitQuest al portapapeles de Windows. No envía mensajes. Desactivar historial y sincronización de portapapeles antes de copiar material sensible. Pegar solo en el chat privado verificado de la titular. Vaciar el portapapeles al terminar.
4. La titular escribe dos veces la contraseña y vuelve a iniciar sesión. Si el enlace caducó o se consumió, generar otro con el mismo comando. La caducidad depende de Auth. El servidor intenta [cerrar las sesiones remotas](https://supabase.com/docs/guides/auth/signout) y descarta las sesiones locales relacionadas. Si aparece el aviso de cierre remoto, revisar las sesiones desde Auth.

**Solo para alta inicial** · Añadir `--invite` al comando. Esto puede crear una cuenta en Auth. Solicita el correo dos veces en privado y no requiere un directorio ya completo. Antes de distribuir el enlace verificar correo y UUID, perfil activo, directorio cargado y disponibilidad de 2.0. Coordinar el alta y la activación por la vigencia del enlace. No usar esta opción para recuperar una cuenta. La administradora puede participar con su propia cuenta. Un tercer perfil sin origen alteraría la validación histórica y el calendario.

### Respaldo inicial en Free

Antes de instalar o invitar, confirmar el destino en Connect y usar una conexión de instalación directa o Session pooler con TLS verify-full y CA verificada. Guardar las exportaciones en una carpeta cifrada fuera de Git. Mantener las contraseñas fuera del historial y del chat.

1. Seguir la [guía de exportación de Supabase](https://supabase.com/docs/guides/platform/migrating-within-supabase/backup-restore) para roles, esquema y datos con una versión compatible de la CLI. Registrar aparte extensiones, ajustes de Auth, redirecciones y permisos. La consulta de inventario no sustituye una copia.
2. Restaurar en una instancia Supabase aislada compatible, con correo y tareas desactivados. Verificar errores, roles, permisos, tablas, recuentos e integridad. Mantener el destino intacto ante diferencias. No sobrescribir fitquest-dev. Repetir antes del corte y después de cambios relevantes.
3. Copiar aparte imágenes y directorio privado. Probar recuperación y permisos por cuenta. Conservar una segunda copia cifrada independiente y registrar solo resultados agregados.

### Copia de la aplicación y ensayo local de restauración

Usar PostgreSQL 17 en PATH, la .venv del proyecto y una terminal interactiva privada. Confirmar FQ_REF, FQ_DB_HOST y FQ_CA por un segundo medio. Elegir dos rutas nuevas en almacenamiento cifrado fuera del repositorio. La herramienta no cifra el volumen. Reservar espacio también para el clúster temporal. Ejecutar con escrituras pausadas y solo con copias propias de confianza.

~~~powershell
# En fitquest, abrir Connect y seleccionar Session pooler, puerto 5432.
# La referencia es la parte del usuario que sigue a postgres. Comparar con Project ID.
$env:FQ_REF = (Read-Host "Referencia del proyecto").Trim()
$env:FQ_DB_HOST = (Read-Host "Host sin puerto ni URL").Trim()
# Usar la CA verificada en Database Settings, SSL Configuration.
$env:FQ_CA = (Resolve-Path -LiteralPath ".\prod-ca-2021.crt" -ErrorAction Stop).Path
$base = (Resolve-Path -LiteralPath (Read-Host "Carpeta privada cifrada existente fuera del repositorio") -ErrorAction Stop).Path
$fecha = Get-Date -Format "yyyyMMdd-HHmmss"
$copia = Join-Path $base "copia-$fecha"
$ensayo = Join-Path $base "ensayo-$fecha"
.\.venv\Scripts\python.exe -B -m scripts.release_backup capture $copia
if ($LASTEXITCODE -ne 0) { throw "Copia incompleta" }
.\.venv\Scripts\python.exe -B -m scripts.release_backup verify $copia
if ($LASTEXITCODE -ne 0) { throw "Revisar la copia" }
.\.venv\Scripts\python.exe -B -m scripts.release_backup restore $copia --destination $ensayo
~~~

Si capture y verify terminaron bien y falló restore, conservar la copia original. Abrir PowerShell en la raíz del repositorio. En una terminal nueva, asignar a `$copia` la ruta de la carpeta que contiene app.dump y manifest.json. Reintentar solo la restauración en una carpeta nueva junto a la copia.

~~~powershell
if (-not $copia) { $copia = Read-Host "Ruta de la carpeta copia ya verificada" }
$ensayo = Join-Path (Split-Path -Parent $copia) ("ensayo-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
.\.venv\Scripts\python.exe -B -m scripts.release_backup restore $copia --destination $ensayo
~~~

- La captura solicita localmente la contraseña de instalación y, solo si hay imágenes, una clave secreta de Storage. Nunca poner esta clave en Render, frontend, argumentos ni Git. Se exportan public y fitquest en una instantánea y se descargan los objetos del bucket con su inventario estable. Conservar el manifiesto privado junto con la copia.
- La verificación compara archivos y huellas SHA-256. La restauración reconstruye la base en un clúster efímero de loopback con Auth y Storage simulados, compara recuentos y descarta el clúster. Conserva las imágenes recuperadas en la segunda carpeta privada. Una carpeta incompleta exige repetir en una ubicación nueva.
- La copia de aplicación no incluye contraseñas de Auth, configuración de Supabase, roles globales ni el directorio de cuentas. Completar el respaldo de plataforma y la restauración aislada anteriores. La herramienta no publica ni restaura sobre producción.

### Storage privado de 11C

**Instalado en fitquest el 22 de diciembre de 2026.** No repetir 007. El procedimiento de alta siguiente corresponde a un destino nuevo. Para el existente comprobar las dos políticas según [T-20](TESTING.md#storage-007).

Después del respaldo verificado y del lote 001–005, crear mediante la [API de Storage](https://supabase.com/docs/guides/storage/management/create-buckets) el bucket privado `fitquest-media` con límite de 200000 bytes por objeto o 200 KB del panel (204800 bytes) y únicamente `image/webp`. No crear políticas automáticas. Revisar y aplicar una sola vez [007_storage.sql](../release/007_storage.sql) en el destino confirmado. Es independiente de la carga de calendario 006. La instalación se detiene ante políticas previas que requieran revisión. Verificar que fitquest sigue fuera de Data API y que el bucket es privado.

En el panel de fitquest, abrir Storage → Buckets → New bucket. Usar el nombre exacto indicado arriba, desactivar Public bucket y activar Restrict file size y Restrict MIME types. Antes de ejecutar 007, comprobar con esta consulta de lectura que hay una fila con public en false, file_size_limit en 200000 o 204800, únicamente image/webp y cero políticas anteriores. Si el resultado difiere, detenerse y revisar los ajustes.

~~~sql
SELECT public, file_size_limit, allowed_mime_types,
       (SELECT count(*) FROM pg_policies
        WHERE schemaname = 'storage' AND tablename = 'objects') AS policies
FROM storage.buckets WHERE id = 'fitquest-media';
~~~

En fitquest ya están instalados 001–007. No repetir el alta de cuentas ni los lotes. [T-22](TESTING.md#perfiles-006) registra los perfiles y el calendario existentes. Antes de cualquier corte probar el cargador con una copia de esta base. Debe conservar los UUID de perfiles, temporadas, bimestres y franjas existentes. El cargador temporal actual no resuelve este caso.

Usar `FQ_STORAGE=supabase` con la clave publicable y la sesión de cada participante. Probar con cuentas autorizadas que otra cuenta no puede listar, leer ni insertar en la carpeta ajena. Comprobar que no hay sobreescritura, acceso anónimo ni URL pública. Las imágenes históricas se preparan en local. Su transferencia al bucket con credencial de instalación y verificación de huellas queda para el corte de 11D.

El aviso de administración se muestra desde el 90 % y se actualiza al abrir la aplicación, al subir una foto y periódicamente. Suma los tamaños registrados en Storage del proyecto, incluyendo Visión. `FQ_STORAGE_BYTES` permite ajustar el presupuesto en bytes, por defecto 1000000000. Descontar el consumo de otros proyectos que compartan cuota y comprobar Usage periódicamente. La cifra no mide transferencia.

### Mapa privado vigente

El directorio está en el equipo de administración con permisos del usuario de Windows. Establecer en la terminal privada `$env:FQ_DIRECTORY = Join-Path $env:LOCALAPPDATA 'FitQuest-11C\directory.json'`. Mantener una copia cifrada del directorio y de su archivo hermano `directory.excluded`. Este último identifica por huella la única cuenta excluida de la importación. Conservarlo solo para la conciliación local. El servidor requiere únicamente el directorio privado.

En el ensayo autorizado usar `--release-history --private-map`. La selección en memoria se realiza antes de validar totales y descargar archivos. Una identidad adicional o una variación del número de hitos sin titular requiere revisión. No ampliar la selección para resolver un error. No enviar invitaciones hasta que 2.0 esté disponible.

### Secuencia de preparación

1. Confirmar proyecto, versión, btree_gist en extensions, ausencia de esquema fitquest y roles previos, Auth por invitación, copias recuperables y costes. Mantener fitquest fuera de los esquemas expuestos a la API pública.
2. Preparar las cuentas sin enviar enlaces y verificar los correos y UUID. Preparar un archivo JSON UTF-8 privado fuera del repositorio. Cada clave es un alias público único de 1 a 32 caracteres que comienza por letra y solo admite letras ASCII minúsculas, números y guion bajo. Su valor es un objeto con uid, email en minúsculas, role (admin o participant) y legacy con la cuenta exacta de Sheets. Nunca incluir contraseñas.
3. Apuntar FQ_DIRECTORY al archivo de cuentas históricas y añadir --private-map al ensayo --release-history. Verifica formato, unicidad, exactamente una administradora y cobertura contra el origen. Nunca inferir el rol por orden de las filas. Confirmar por separado el mapa contra Auth.
4. **Instalación inicial ya detectada en fitquest el 22 de diciembre ([T-19](TESTING.md#instalacion-11c)). No repetir en este proyecto.** Para una base nueva, revisar el SQL generado con el comando siguiente. Solo imprime el lote 001–005. No aplicarlo hasta confirmar el destino y disponer de respaldo. Los roles fq_app y fq_discord nacen sin LOGIN. Habilitarlos con claves independientes por canal privado al activar cada servicio. Separar el rol de instalación. Crear perfiles por UUID con display_name igual al alias y rol explícito. Revisar altas, fechas y franjas de release/006_calendar.sql antes de ejecutarlo una sola vez en transacción tras los perfiles.

~~~powershell
.\.venv\Scripts\python.exe -B scripts/prepare_release.py
~~~

5. Elegir alojamiento con HTTPS, proceso WSGI único, host y esquema verificados y Storage privado con copia cifrada independiente. Configurar de forma privada FQ_ORIGIN (URL HTTPS sin barra final), FQ_REF, FQ_DB_HOST (directo o Session pooler), FQ_CA, FQ_DB_PASSWORD del rol web, FQ_PUBLISHABLE_KEY, FQ_DIRECTORY y FQ_STORAGE=supabase. Evitar registrar consultas, cuerpos o cabeceras.
6. Tras aprobar la importación y el alojamiento, configurar la fábrica WSGI backend.release:create() y validar GET /healthz, sesiones, aislamiento y edición. Ensayar los comandos de arranque, pausa y recuperación del alojamiento elegido. Nunca publicar el servidor de pruebas.

### Controles antes de 11D y 11E

- Con el directorio privado confirmado, repetir --release-history --private-map --media. Verificar que los dos hitos sin titular quedan excluidos de producción según D-70, sin modificar Sheets. Detener la generación de nuevos retos de 1.0 en la ventana autorizada, dejar vencer los vigentes y exigir cero publicaciones sin cerrar al repetir con la fuente congelada.
- El cargador de 11D solo acepta bases temporales locales. Comprueba el catálogo, bloquea el destino, simula con rollback, aplica en transacción y compara cada tabla. No mezclar los perfiles y el calendario de una carga completa con altas manuales duplicadas. Antes de usar un destino real faltan la conexión al destino autorizado, las comprobaciones de identidad contra Auth, el respaldo recuperable de archivos y el ensayo del diferencial. Ante fallo previo al commit usar rollback. Tras el commit verificar una restauración aislada.
- Después de configurar la infraestructura, añadir --config a la comprobación de despliegue para validar variables, directorio y proveedor seleccionado sin abrir conexiones. Solo con autorización de 11E usar --smoke en su lugar. Este último conecta con el destino configurado, ejecuta la fábrica WSGI y comprueba salud, interfaz, bloqueo anónimo y rechazo de otro origen sin publicar puertos. No comprueba el proxy HTTPS ni el acceso real de una participante.
- D-86 autoriza el bot 2.0 y los avisos junto con la web. Seguir CORTE 4.1–7 y comprobar los canales reales.

## Repetir el ensayo desde PowerShell

Desde la raíz, con PostgreSQL 17 y sus utilidades disponibles, entorno virtual de desarrollo y acceso de lectura a la fuente configurado localmente, ejecutar `.\.venv\Scripts\python.exe -B tests/check_sql.py --sample`. El proceso utiliza una muestra de las primeras 500 filas, compara registros y puntos, repite, altera una copia en memoria para comprobar detección de cambios, restaura en otra base y elimina el directorio temporal. No produce un archivo para subir. La identidad por orden de aparición solo vale dentro de este ensayo.

Para ampliar los hábitos numéricos sin cambiar la muestra, sustituir `--sample` por `--sample-habits`. El proceso distingue puntos ausentes de cero y aparta las claves repetidas. Excluye fotos y medidas de Salud.

## Ensayo histórico de T-06

Ejecutar `.\.venv\Scripts\python.exe -B tests/check_sql.py --history-fixture` para la variante sintética. La variante --history usa lectura autorizada del historial en Sheets y una base local temporal. Solo se comparan las cinco hojas indicadas en [arquitectura](ARCHITECTURE.md). El ensayo aplica D-52 y verifica los totales depurados en el destino y tras restaurar. No permite elegir una base remota ni genera una exportación reutilizable.

## Antes de tocar producción

1. Completar el importador integral, validar el mapa privado de cuenta antigua a UUID de Auth y cerrar diferencias. Identificar por clave estable cada hecho y cada movimiento independiente. Conservar el original de los agregados que no permitan reconstrucción. Resolver las claves duplicadas comparando historial y puntuación acumulada. Evitar sumar a la vez detalle y totales. Aplicar D-09 sin reasignar premios y D-55 sin otorgar bonos retroactivos.
2. Revalidar esquema, acceso a fotos e integración del bot en la infraestructura elegida. Los cuatro archivos base solos son insuficientes.
3. Ejecutar regresión, aislamiento de dos usuarios, paridad web y bot, restauración completa y reaplicación de escrituras posteriores a la copia. No iniciar el corte con diferencias críticas.

## Render y UptimeRobot al terminar la migración

Mantener 1.0 hasta el corte. [Render Free](https://render.com/docs/free) descarta escrituras locales en reinicios y suspensiones. Antes de publicar, validar Storage privado y su copia independiente tras reiniciar. El servicio web puede suspenderse tras 15 minutos sin tráfico entrante. Comprobar horas disponibles si se solapan servicios.

- Render. Comparar rama, despliegue automático, compilación, arranque WSGI, puerto, secretos, origen HTTPS y ruta /healthz. Verificar que un reinicio conserva las fotos y no duplica tareas. La fábrica web no inicia Discord.
- UptimeRobot. Comparar la URL del monitor con el origen definitivo y /healthz, revisar método GET, respuesta 200, intervalo y alertas. Probar recuperación. La ruta comprueba el acceso web a PostgreSQL. Verificar aparte la conexión y los horarios de Discord solo tras su autorización.
- Entregar a la administradora una lista por servicio con ajustes necesarios, cambios aplicados y comprobaciones pendientes, incluso si se conserva la URL.

## Pausa previa y ensayo de 11D

Pausa ya confirmada Live el 22 de diciembre. No repetir el cambio. Procedimiento de referencia para 1.0

En Render comprobar que el servicio del bot usa main y corresponde a la versión de origen de la pausa. Si difiere, revisar el cambio antes de desplegar. Seleccionar `fitquest/pausa-retos-1` en Settings → Branch. Mantener variables y comandos. Verificar que f463953 figure Live, que la web funcione y que se sigan validando retos abiertos. No cambiar todavía UptimeRobot ni seleccionar `fitquest/etapas-11a-11b`, que contiene 2.0.

Con la configuración privada del respaldo, FQ_DIRECTORY y su archivo .excluded, ejecutar en terminal privada `python -B -m scripts.release_install RUTA_NUEVA` sobre un volumen cifrado fuera del repositorio. Sin --apply solo lee los servicios y conserva copia, selección e imágenes privadas. Revisar el ensayo antes del corte.

Solo tras cumplir los pasos 1–4 siguientes y confirmar cero vigentes, repetir con otra carpeta nueva y --apply. Mantener cerradas las escrituras. El asistente compara Sheets con la selección inicial, simula la transferencia, verifica fotos y concilia la transacción. Storage queda fuera de la transacción SQL. Si falla, revisar el inventario sin borrar ni sobrescribir objetos. Si falla después del commit, verificar el destino y restaurar la copia final en aislamiento antes de abrir la web.

## Ventana de corte reservada a la administradora

1. Confirmar el proyecto de producción en Connect, verificar el identificador por un segundo medio y usar exclusivamente su conexión TLS verificada. Separar las credenciales de instalación y ejecución. Comprobar Auth, extensión btree_gist en extensions, versión y estado previo del esquema. Si ya hay datos, detener la instalación inicial y preparar una actualización incremental.
2. Pausar escrituras de web, bot y tareas. Registrar la hora y conservar una exportación privada de todas las hojas, referencias de archivos y copia recuperable del destino. Comprobar la restauración antes de continuar.
3. Comprobar qué migraciones están instaladas y aplicar solo las pendientes ya ensayadas en transacción. Usar nombres con esquema como fitquest.profiles fuera del lote. Verificar los UUID y reconciliar los perfiles y calendarios ya existentes sin duplicar altas. Verificar acceso denegado a identidades anónimas, inactivas y cruzadas.
4. Simular con la exportación congelada. Importar por lotes trazables en orden de dependencia, repetir y exigir cero nuevas filas. Conciliar por perfil, fecha, origen y temporada los hábitos, mediciones, planes, sesiones, movimientos, resultados, logros, rachas, premios, castigos, fotos y referencias. Comparar los seis bimestres y su suma anual. Documentar exclusiones aprobadas.
5. Probar lectura, escritura y corrección desde la versión de producción con el rol limitado. Activar el servicio conjunto de CORTE tras validación privada y con el bot 1.0 detenido. Revisar errores, totales y envíos duplicados. Conservar Sheets congelado durante la revisión.

## Orden de arranque en el corte

1. Mantén cerrado el acceso de participantes y desactivadas las tareas. Verifica copia restaurable, versión del código, huella del destino y hora del último cambio del origen. Comprueba que el origen está congelado.
2. Tras la importación conciliada, levanta solo la web y API del candidato validado en 11A. Comprueba estado sin datos sensibles, login y renovación, rutas privadas y ausencia de credenciales en el navegador. Verifica con dos cuentas que ninguna ve mediciones, notas o fotos de la otra.
3. Compara una semana cerrada y otra en curso, seis bimestres y anual. Revisa que los desbloqueos anteriores no conceden puntos nuevos. Verifica una corrección controlada y su reversión. La última captura válida debe prevalecer y el premio previo conservarse.
4. Abre el acceso gradualmente. Verifica Perfil, Plan, Registro, Metas, imágenes, tiempos de respuesta y errores. Si hay una discrepancia crítica, suspende escrituras y ejecuta la reversión.
5. Con permiso de envíos, inicia el bot de producción con vínculos y destinos revisados. Asegura que el bot anterior está detenido. Verifica consentimiento, una notificación programada, una cancelada, una reanudación sin repetición y la siguiente ejecución de cierre. Supervisa el primer día y el primer cambio de semana y conserva la copia del origen.

## Reversión

Antes de aceptar escrituras nuevas, detener el servidor nuevo y volver al anterior con su configuración original. Después de aceptar escrituras, congelar ambos canales, respaldar el destino y conciliar el diferencial desde el corte antes de reabrir Sheets o restaurar una versión compatible. No sobrescribir operaciones nuevas con una copia anterior.
