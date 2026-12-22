# FitQuest · De la pausa al estreno web

**Actualización D-87.** El destino actual ya recibió 008 y 009. No repetir el corte ni el reinicio. En instalaciones nuevas aplicar también `release/008_preferences.sql` después de 007 antes de iniciar esta versión. Excluir 009, que archiva logros existentes.

Orden para el proyecto ya instalado. No repetir 001–007, preparar cuentas ni crear otro servicio. Usar la misma ventana privada de PowerShell en la raíz del proyecto. No pegar contraseñas en comandos, Git, chats ni SQL Editor. El corte requiere intervención local. Consultar [PRODUCTION](PRODUCTION.md) para las comprobaciones y la reversión.

## 1. Ahora, con 1.0 todavía activa

En Render confirmar que el servicio actual usa Python nativo, raíz del repositorio y permite cambiar rama, Build Command y Start Command. Anotar la configuración anterior sin copiar secretos al repositorio. Mantener el plan Free y desactivar Auto-Deploy. Si usa Docker u otra raíz, detener aquí y adaptar el despliegue antes de interrumpir 1.0.

En Supabase → fitquest → Connect seleccionar Session pooler, puerto 5432. Comparar la referencia con Project ID. Usar el certificado de producción ya verificado. El origen es la URL HTTPS actual de Render sin barra final. Usar PostgreSQL 17 en PATH.

~~~powershell
$py = '.\.venv\Scripts\python.exe'
$env:FQ_REF = (Read-Host 'Referencia de fitquest').Trim()
$env:FQ_DB_HOST = (Read-Host 'Host del Session pooler sin puerto').Trim()
$env:FQ_CA = (Resolve-Path .\prod-ca-2021.crt -ErrorAction Stop).Path
$env:FQ_DIRECTORY = Join-Path $env:LOCALAPPDATA 'FitQuest-11C\directory.json'
$env:FQ_ORIGIN = (Read-Host 'URL HTTPS de Render').Trim().TrimEnd('/')
$base = (Resolve-Path -LiteralPath (Read-Host 'Carpeta privada cifrada existente fuera del repositorio') -ErrorAction Stop).Path
$ensayo = Join-Path $base ("ensayo-" + (Get-Date -Format yyyyMMdd-HHmmss))
& $py -B -m scripts.release_install $ensayo
~~~

Introduce la contraseña de instalación de Postgres solo en el prompt. Exigir cero vigentes, cero diferencias sin justificar, repetición sin altas y «Ensayo finalizado sin escrituras remotas». Ante error conservar 1.0 y revisar la causa. No reutilizar la carpeta. Preparar el directorio web reducido con solo alias, UUID y correo.

~~~powershell
& $py -B -c "import os,json; from pathlib import Path; from backend.release import read_directory; p=Path(os.environ['FQ_DIRECTORY']); d=read_directory(p); f=p.with_name('directory-web.json'); f.write_text(json.dumps({a:{k:r[k] for k in ('uid','email')} for a,r in d.items()}),encoding='utf8'); read_directory(f)"
~~~

## 2. Congelar y respaldar

Acordar la pausa con ambas participantes. Pausar el monitor en UptimeRobot. En Render suspender el servicio 1.0 y cualquier proceso aparte que escriba en Sheets. Verificar que el bot y las tareas se detuvieron, impedir ediciones manuales y anotar la hora. En Google Sheets descargar el libro completo como Excel al volumen cifrado, abrirlo y comprobar pestañas y últimas filas. Conservar el original congelado, Cloudinary y el mapa privado con su exclusión. No borrar la tercera cuenta. Repetir el ensayo del paso 1 con otra carpeta nueva si hubo cambios. Verificar la copia, conteos por cuenta, puntos, clasificación y archivos antes de aplicar.

## 3. Importar una vez

Solo con el origen congelado y respaldado, las dos cuentas verificadas y el ensayo conforme. Los roles de servicio deben seguir sin LOGIN.

~~~powershell
$corte = Join-Path $base ("corte-" + (Get-Date -Format yyyyMMdd-HHmmss))
& $py -B -m scripts.release_install $corte --apply
~~~

Escribir CORTE solo si se cumplen esas condiciones. Introducir localmente la contraseña de instalación y la clave secreta de Storage de fitquest cuando se soliciten. Esperar «Corte y restauración verificados». Conservar before, after, selección e imágenes en almacenamiento cifrado. Si falla, detenerse. Storage puede haber recibido archivos aunque SQL se haya revertido. Si ya hubo commit, comprobar primero el destino y la copia final. Nunca repetir a ciegas.

El incidente de pg_attver del 22 de diciembre se diagnosticó antes de importar y se corrigió en T-26. Para ese intento concreto, conservar la carpeta fallida y generar una nueva con el bloque del paso 3 tras confirmar la congelación y exportación de 1.0. Otros fallos requieren comprobar el estado del destino antes de reintentar.

Tras los incidentes posteriores de T-27, comprobar de nuevo con el ensayo sin --apply en carpeta nueva. Si falla, conservar el código HTTP o SQLSTATE y la etapa, sin compartir credenciales. Si pasa y el origen continúa congelado y respaldado, seguir el paso 3.

## 4. Habilitar únicamente la web

**Corte terminado.** La administradora ya confirmó el corte y la restauración. No repetir pasos 1–3. Se preparó el directorio web reducido y se compiló la interfaz. Mantener 1.0 detenida.

En la misma terminal de PowerShell del corte ejecutar

~~~powershell
.\.venv\Scripts\python.exe -B -m scripts.activate_web
~~~

Introducir la clave publicable sb_publishable_ de fitquest, una contraseña nueva y exclusiva de fq_app dos veces y por último la contraseña existente de postgres. Guardar la nueva en un gestor de contraseñas para FQ_DB_PASSWORD en Render. Si fq_app ya está habilitado, usar la contraseña existente. El comando conserva su contraseña en ese caso. No usa la clave secreta de Storage. Los valores no se muestran al escribir.

El comando valida el destino, habilita únicamente fq_app y arranca la aplicación en privado sin abrir puertos. Al aparecer «Web privada lista para Render» continuar con el paso 5. Si falla después de habilitar el rol, no repetir la importación. Mantener desactivado el registro público.

### 4.1. Activar Discord junto con la web

El rol web ya tiene LOGIN. Con la misma ventana de PowerShell del corte ejecutar una vez

~~~powershell
.\.venv\Scripts\python.exe -B -m scripts.activate_discord
~~~

Introducir la contraseña existente de postgres y luego crear una contraseña exclusiva de fq_discord dos veces. Guardarla como FQ_DISCORD_PASSWORD en Render. No reutilizar la de fq_app. El comando solo habilita el rol. Si ya está habilitado, conserva la contraseña existente.

En Discord activar Modo desarrollador en Ajustes de usuario → Avanzado. Clic derecho sobre el servidor privado → Copiar ID del servidor. El bot anterior debe pertenecer a ese servidor con Message Content Intent activado en Discord Developer Portal → Bot. Necesita ver y escribir en canales únicos llamados retos, registro-diario y sistema-bot, y adjuntar archivos en retos. Si existe estadisticas también debe poder escribir allí. Mantener detenido el bot 1.0.

## 5. Configurar el servicio existente de Render

Mantener suspendida 1.0 mientras se cambian los ajustes. Si el panel obliga a reanudar el proceso anterior, detenerse antes de hacerlo. No dejar dos escritores. Mantener Auto-Deploy apagado y usar la rama revisada `fitquest/etapas-11a-11b`. No se necesita un merge para desplegar esa rama. Verificar que incluye requirements-release.txt. Usar Node 22.12 o superior compatible con Vite y Python compatible con el entorno validado.

En Environment → Secret Files crear `prod-ca-2021.crt` y `directory-web.json` con el contenido de los archivos del paso 1. Ver [archivos secretos de Render](https://render.com/docs/configure-environment-variables). No subir el mapa histórico ni el archivo de exclusión.

| Variable | Valor |
|---|---|
| FQ_ORIGIN | URL HTTPS exacta del servicio, sin barra final |
| FQ_REF | Project ID de fitquest |
| FQ_DB_HOST | Host del Session pooler sin puerto |
| FQ_DB_PASSWORD | Contraseña exclusiva de fq_app |
| FQ_PUBLISHABLE_KEY | Clave publicable del proyecto |
| FQ_CA | /etc/secrets/prod-ca-2021.crt |
| FQ_DIRECTORY | /etc/secrets/directory-web.json |
| FQ_STORAGE | supabase |
| TOKEN | Conservar el token existente del bot de Discord |
| FQ_DISCORD_GUILD_ID | ID numérico del servidor privado |
| FQ_DISCORD_PASSWORD | Contraseña de fq_discord del paso 4.1 |

Conservar las credenciales anteriores en un gestor privado para reversión y retirar del entorno web los secretos de Google y Cloudinary. No cargar la contraseña de instalación ni la clave secreta de Supabase en Render.

**Build Command**

~~~sh
python -m pip install -r requirements-release.txt && npm --prefix frontend ci --include=dev && npm --prefix frontend run build:release && python -B -m scripts.check_deployment
~~~

**Start Command** para el servicio detrás del [HTTPS de Render](https://render.com/docs/web-services) con [Waitress](https://docs.pylonsproject.org/projects/waitress/en/stable/runner.html)

~~~sh
python -B -m scripts.serve_fitquest
~~~

Usar una instancia y Health Check Path `/healthz`. Confirmar que el siguiente arranque corresponde a 2.0 antes de reanudar y desplegar el commit revisado. Mantener el acceso limitado a las dos titulares. Comprobar Live y abrir la URL seguida de `/healthz`. Esperar HTTP 200 y `{"ok":true}`. En incógnito comprobar que se solicita login y que /api/profile devuelve 401 sin sesión.

En Logs confirmar «Discord 2.0 conectado. Canales preparados.» El arranque conjunto puede publicar de inmediato las rondas pendientes del día en #retos. /healthz comprueba la web y PostgreSQL, no Discord. Si solo falla el bot, revisar el registro de Render. Para pausar el bot sin detener la web se puede volver temporalmente al arranque web `waitress-serve --listen=0.0.0.0:$PORT --url-scheme=https --threads=1 --call backend.release:create`.

## 6. Activación y aceptación

En la terminal privada del paso 1, generar primero tu invitación y después la de Diana. Ejecutar una vez por persona. Verificar los correos contra las cuentas ya preparadas en Authentication → Users. No crear duplicados. Ante rechazo, comprobar estado y UUID antes de repetir.

~~~powershell
& $py -B -m scripts.auth_link --invite
~~~

Confirmar el origen, introducir dos veces el correo y usar la clave secreta solo en el prompt local. El enlace queda en el portapapeles. Abrir el propio o compartir exclusivamente con su titular y vaciar el portapapeles. Cada una define su contraseña. Para recuperar una cuenta ya activada ejecutar `& $py -B -m scripts.auth_link` sin --invite y usar su alias.

Con sesiones separadas comprobar permisos de administración, aislamiento de datos y fotos, F5, cierre y reingreso, históricos, semanas, seis bimestres, anual y clasificación. Antes de abrir registros normales comprobar una edición controlada, revertirla y verificar que no duplique puntos. Comprobar persistencia de una foto tras reinicio y volver a iniciar sesión si se pierde la sesión en memoria. Conservar el respaldo y registrar cualquier escritura posterior.

## 7. Monitor y cierre

Actualizar el monitor HTTP de UptimeRobot a la URL HTTPS más `/healthz`, método GET, respuesta 200 y alertas. Reanudar y confirmar una comprobación satisfactoria. No asumir servicio permanente ni usar el monitor para eludir la suspensión del [plan Free](https://render.com/docs/free). Revisar horas, uso de Storage y aviso al 90 %. Mantener Sheets congelado y Cloudinary intacto hasta aceptar la transición. No borrar la rama de pausa. Revisar el diff y coordinar la integración en main por separado.

Si hay discrepancias, cerrar escrituras. Antes de cualquier escritura nueva se puede volver al servicio anterior restaurando rama, comandos, secretos y monitor. Después de altas, cambios de contraseña o registros nuevos, respaldar y conciliar los cambios antes de reabrir la versión anterior. Ver [reversión](PRODUCTION.md).

### Discord después del acceso web

Cada participante permite mensajes privados del servidor, envía `!vincular` por privado al bot y canjea el código en Perfil → Configuración → Discord en cinco minutos. Pulsar Activar avisos privados. En #retos elegir notificaciones de todos los mensajes. El bot no menciona a todo el servidor.

Hora de Ciudad de México. Mini diario, semanales el lunes y bingo el miércoles a las 05:00 en #retos. Cierre el lunes a las 06:00. Recordatorio diario en #registro-diario a las 23:00. Comidas y entrenamientos por privado según programación y preferencias. La administradora vinculada puede publicar manualmente con `!reto_semanal`, `!mini_reto` y `!bingo`. Antes de publicar comprobar si existe la ronda de hoy.

El servicio gratuito puede suspenderse. Al reconectar se recuperan solo publicaciones pendientes del mismo día. Los recordatorios personales requieren conexión a la hora indicada. No repetir envíos inciertos sin revisar el canal. No ejecutar bot.py ni un segundo proceso de tareas.
