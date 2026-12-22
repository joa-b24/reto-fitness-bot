# FitQuest · De la pausa al estreno web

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

Con la conciliación aprobada, generar y guardar en el gestor de contraseñas una contraseña nueva exclusiva de fq_app. Conectar desde PowerShell con la contraseña de instalación.

~~~powershell
psql "host=$env:FQ_DB_HOST port=5432 dbname=postgres user=postgres.$env:FQ_REF sslmode=verify-full sslrootcert='$env:FQ_CA'" -X -W -v ON_ERROR_STOP=1
~~~

Dentro de psql ejecutar línea a línea. En la primera línea introducir dos veces la nueva contraseña. Ante cualquier error salir sin habilitar LOGIN.

~~~text
\password fq_app
ALTER ROLE fq_app LOGIN;
SELECT rolname, rolcanlogin, rolsuper, rolbypassrls FROM pg_roles WHERE rolname IN ('fq_app','fq_discord');
\q
~~~

Solo fq_app debe permitir login. Ninguno debe ser superusuario ni omitir RLS. Probar la web en privado sin abrir puertos.

~~~powershell
$env:FQ_STORAGE = 'supabase'
$env:FQ_PUBLISHABLE_KEY = (Read-Host 'Clave publicable de fitquest').Trim()
$env:FQ_DB_PASSWORD = [System.Net.NetworkCredential]::new('',(Read-Host 'Clave de fq_app' -AsSecureString)).Password
try {
  npm.cmd --prefix frontend run build:release
  if ($LASTEXITCODE) { throw 'Fallo al compilar' }
  & $py -B -m scripts.check_deployment --smoke
} finally { Remove-Item Env:FQ_DB_PASSWORD }
~~~

Exigir «Servicio privado comprobado sin abrir puertos». Mantener desactivado el registro público de Supabase. No activar Discord.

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

Conservar las credenciales anteriores en un gestor privado para reversión y retirar del entorno web los secretos de Discord, Google y Cloudinary. No cargar la contraseña de instalación ni la clave secreta de Supabase en Render.

**Build Command**

~~~sh
python -m pip install -r requirements-release.txt && npm --prefix frontend ci --include=dev && npm --prefix frontend run build:release && python -B -m scripts.check_deployment
~~~

**Start Command** para el servicio detrás del [HTTPS de Render](https://render.com/docs/web-services) con [Waitress](https://docs.pylonsproject.org/projects/waitress/en/stable/runner.html)

~~~sh
waitress-serve --listen=0.0.0.0:$PORT --url-scheme=https --threads=1 --call backend.release:create
~~~

Usar una instancia y Health Check Path `/healthz`. Confirmar que el siguiente arranque corresponde a 2.0 antes de reanudar y desplegar el commit revisado. Mantener el acceso limitado a las dos titulares. Comprobar Live y abrir la URL seguida de `/healthz`. Esperar HTTP 200 y `{"ok":true}`. En incógnito comprobar que se solicita login y que /api/profile devuelve 401 sin sesión.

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

Discord 2.0 está fuera de la publicación web autorizada. Seguirá apagado al detener 1.0. Su activación posterior requiere autorización separada, rol y secretos propios, canales configurados, vinculación privada con `!vincular`, una sola instancia de tareas y validación de envíos. No ejecutar el bot antiguo contra Sheets.
