# Arquitectura y datos

## Punto de partida histórico

El [README raíz](../README.md), secciones 1–6, documenta archivos, hojas, configuración y operación de 1.0. Flask en keep_alive.py sirve React y API. Web y bot acceden a Sheets por caminos distintos. Cloudinary aloja imágenes. El selector de perfiles no autentica. Consultar [PROGRESS](PROGRESS.md) para deuda y estado real.

## Etapa 2 implementada localmente

- keep_alive.py mantiene app para WSGI y el servidor. La fábrica create_app de backend/api/__init__.py registra dashboard, planning, challenges y records. El proveedor de hojas y el ejecutor de tareas son inyectables. Cada revisión de logros en segundo plano abre contexto propio de la aplicación.
- bot.py crea Discord solo al arrancar. tasks.start_tasks protege los diez bucles al reconectar. Ejecutar una única instancia de bot. En un entorno autorizado, con el Python de .venv, usar python bot.py para ambos servicios o python bot.py --bot-only y python keep_alive.py en procesos separados. No mezclar ambos modos. El servidor web directo conserva el modo de desarrollo. Para pruebas aisladas usar exclusivamente la [demo](TESTING.md).
- sheets.py conserva la entrada previa. backend/repositories/google_sheets.py carga credenciales y cliente al primer acceso. config.py no inicia Google ni escribe logs al importarse. Sin cambios en esquemas de hojas.
- backend/services/scoring.py aplica umbrales, antimetas, penalizaciones y escritura común de hábitos y mediciones. achievements.py conserva el evaluador web. Los criterios distintos de logros en Discord se mantienen hasta contrastar los catálogos.
- Caché JSON local por aplicación, ruta, consulta y revisión de hojas, con límite de 256 entradas y TTL anteriores. Los POST y el vaciado manual invalidan lecturas. Las escrituras del adaptador cambian la revisión en el mismo proceso. Procesos separados y ediciones externas dependen del TTL o del vaciado manual. En vistas que antes devolvían una lista vacía al fallar, se conserva dicha respuesta con cabecera X-FitQuest-Read de valor unavailable. Las respuestas parciales llevan partial. Ninguna de estas respuestas se conserva en caché.
- GET /api/latest aplica user antes de limit si se proporciona. El selector actual aún no autentica. El filtro no sustituye los permisos de etapa 3.

## Destino propuesto

React/Vite con JSX, SWR, Recharts, Lucide y CSS Modules → API Flask → servicios Python → repositorios → PostgreSQL en Supabase. Bot discord.py y tareas programadas invocan los mismos servicios. Separar procesos web y bot, con un único ejecutor de tareas. Mantener adaptador Sheets durante la transición. SQLAlchemy y Alembic son propuestas, no dependencias instaladas por esta fase.

- backend/api valida sesión y entrada. backend/services aplica reglas y transacciones. backend/repositories encapsula almacenamiento. backend/models y migrations definen restricciones y cambios. Mantener entradas compatibles durante la extracción.
- Supabase Auth identifica a la participante. Resolver identidad desde sesión validada o vínculo único con Discord. Autorizar por propietaria y rol en API y con políticas de acceso por fila donde corresponda. Administración de catálogos no da acceso automático a datos privados.
- Aislar cachés por cuenta y todos los parámetros relevantes. Invalidar consultas afectadas al guardar. Distinguir error de lectura y conjunto vacío.
- Conservar referencias de imágenes hasta validar acceso restringido y migración. Evaluar almacenamiento privado por separado. Avisos personales por canal privado, resultados comunes en canal compartido.

## Etapa 3A · Diseño físico local

El SQL en migrations define el primer esquema comprobado en PostgreSQL 17.3. Lote aplicado en desarrollo según la validación de 3B. El adaptador 3D se verificó en desarrollo. El modelo lógico de abajo sirve de mapa. Para columnas y claves consultar las migraciones en orden.

| Archivo | Responsabilidad |
|---|---|
| [001_core.sql](../migrations/001_core.sql) | Identidad vinculada a Auth, calendario, diario, objetivos de hábitos con vigencia, revisiones e identificación de filas importadas. |
| [002_planning.sql](../migrations/002_planning.sql) | Deporte, comidas, ingredientes, inventario y metas personales. Claves compuestas impiden enlaces entre propietarias. |
| [003_competition.sql](../migrations/003_competition.sql) | Movimientos únicos por perfil, tipo de origen, referencia y regla. Catálogos e instancias, recompensas, avisos y vista de totales. |
| [004_access.sql](../migrations/004_access.sql) | Permisos mínimos, seguridad por fila en las 45 tablas y lectura de datos propios, catálogos y metas compartidas. |

Las cuatro migraciones forman un lote inicial atómico. Ejecutar por orden con una transacción única y detenerse al primer error. La creación de esquema exige un destino vacío. SET LOCAL requiere transacción. No ejecutar cada archivo suelto. No se incluye borrado en cascada. Antes del commit se revierte todo mediante ROLLBACK. Después se requiere respaldo comprobado y migración correctiva o restauración coordinada. El ensayo de [TESTING](TESTING.md) comprueba únicamente el primer caso.

- Preferencias y notificaciones se agrupan en profiles. Los valores diarios de descanso se conservan como hábitos. Los agregados deportivos y de comidas heredados podrán conservarse sin inventar detalle. Los consumos admiten una copia histórica de su composición. El adaptador deberá validar el contenido de JSON, unidades y zona horaria.
- Los periodos usan fechas inclusivas y se validan al cierre de la transacción. Una temporada activa exige cobertura completa sin solapamientos. Se admite archivar 2026 sin periodos. competition_totals calcula cada bimestre y el anual (period_id nulo) desde el mismo conjunto. Filtrar el nivel antes de sumar. No hay semillas reales ni lógica de premios o cierres retroactivos.
- Un registro realizado referencia un diario de la misma persona y día. El diario bloquea fechas futuras en la zona del perfil. La planificación sí admite fechas futuras. Las referencias de origen de puntuación deben ser estables al reintentar o corregir. El importador de T-06 se limita a un clúster local descartable.
- Roles de cliente sin escritura. Un perfil activo puede consultar sus filas bajo RLS. Compartir una meta expone su definición completa al grupo, sin lecturas de notas ni historial ajenos. Las tablas internas y la vista de clasificación quedan reservadas al servidor. Faltan configurar el rol limitado de Flask, validar sesiones y comprobar permisos de archivos reales. No usar el propietario de las tablas como rol habitual del backend.

### Preparación de 3B · fitquest-dev (Free)

Proyecto Supabase de pruebas vacío, independiente de producción, con PostgreSQL compatible (17 recomendado), extensión btree_gist en extensions, esquema fitquest fuera de los esquemas publicados y conexión de migración con capacidad de crear esquema, tablas, funciones y políticas. Verificar auth.users(id), auth.uid(), anon y authenticated. Crear solo identidades sintéticas de prueba y mantener registro público y sesiones anónimas desactivados. Sin envíos ni invitaciones hasta acordarlos. Mantener las credenciales fuera de Git y del chat. Nunca ejecutar tests/sql/bootstrap.sql en Supabase. No se necesita acceso a Google Sheets para configurar el esquema.

Referencias consultadas · [Supabase Auth y perfiles](https://supabase.com/docs/guides/auth/managing-user-data), [políticas de acceso](https://supabase.com/docs/guides/database/postgres/row-level-security), [rangos PostgreSQL](https://www.postgresql.org/docs/17/rangetypes.html).

## Esquema lógico propuesto

Nombres conceptuales. Antes de importar se deben contrastar columnas y fórmulas reales con el primer diseño físico. UUID como clave, fechas locales para hechos y marcas temporales para auditoría. Zona inicial America/Mexico_City.

| Dominio | Relaciones y restricciones |
|---|---|
| Identidad | profiles enlaza Auth, rol, zona y estado. user_settings, notification_settings y discord_connections por cuenta. Identificador de Discord único. |
| Temporadas | seasons contiene competition_periods sin solapamientos y con cobertura completa. season_participants único por temporada y perfil. checkpoints compartidos o por participante. |
| Diario | daily_logs único por perfil y fecha. habits y habit_targets con vigencia. habit_entries único por diario y hábito agregado. health_measurements por tipo, sleep_entries, progress_photos y entry_revisions. |
| Deporte | training_plans → training_phases → planned_sessions. workout_sessions referencia opcionalmente una previsión y enlaza activities. Varias sesiones por día. |
| Nutrición | nutrition_targets con vigencia, meal_slots por perfil, ingredients con unidad y base nutricional, inventory_items por propietario e ingrediente, recipes y recipe_ingredients con cantidad decimal. planned_meals única por perfil, fecha y horario. meal_entries guarda consumo real, referencia opcional y composición efectiva histórica. |
| Objetivos | goal_groups → goals con tipo, unidad, valores, periodo, vencimiento y visibilidad. goal_entries conserva mediciones, goal_steps etapas y goal_challenges vínculos explícitos. |
| Competición | point_events con perfil, fecha efectiva, regla y origen. challenges → challenge_instances → challenge_results. achievements y user_achievements, bingo_boards y bingo_cells, reward_catalog por tipo y reward_assignments, hard75_settings. |
| Apoyo | vision_items, notification_deliveries con clave única por evento y destinataria, migration_records para conciliar origen y destino. |

Guardar corrección, revisión y efecto puntuable en transacción. Un efecto vigente por origen y regla. Evitar que reintentos web/bot repitan efectos. Sumar point_events por participante e intervalo con inicio incluido y fin exclusivo. Sin contadores independientes por ranking. D-09 se aplica mediante scripts/dev_competition.sql. Los disparadores capturan la ganadora antes de editar y comparan al confirmar la transacción. winner_reviews usa RLS por participación y permisos por columna. GET /api/competition expone avisos para Inicio y Perfil → Puntos.

backend/services/catalog.py carga catálogos por clave y restaura desbloqueos sin emitir puntos. competition.py comparte las reglas de logros, ajustes y retos semanales, publica instancias y cierra semanas en transacción. GET /api/retos entrega casillas ordenadas. POST /api/claim recibe instance y cells con cuatro índices distintos de 0 a 15. El servidor verifica geometría, vigencia y pertenencia, conserva un resultado y un movimiento por usuaria e instancia. Solo los tableros antiguos sin casillas admiten clave. El proceso de cierre requiere permisos de mantenimiento y queda separado del rol web.

## Contratos HTTP previstos

Rutas relativas a /api. Preservar contratos anteriores mientras se migra cada pantalla.

| Operación | Recursos |
|---|---|
| GET | /me, /seasons, /seasons/{id}/periods, /ranking, /health, /retos, /hard75, /logros |
| GET y PATCH | /registro/{fecha} para leer y corregir campos específicos. Mantener POST /registro como adaptador temporal. |
| GET, POST y PATCH según recurso | /activities, /plan/sessions, /workouts, /goals, /goals/{id}/entries |
| Lectura y edición por propietaria | /nutrition/plan, /nutrition/recipes, /nutrition/inventory, /nutrition/targets, /nutrition/entries |
| GET calculado | /nutrition/shopping |

## Reutilización del Meal Planner

Fuente externa meal_planner (1).html, revisada estáticamente. No está versionada aquí. React 18 y Babel por CDN, estado en memoria, 27 alimentos en siete categorías, nueve comidas en cinco categorías y seis horarios por siete días. Se usó para adaptar el catálogo, los cálculos y los flujos del laboratorio. El original sigue fuera de Git.

- Adaptar PlanView, DayDetail, TargetBar, MenuView, InventoryView, ShoppingView y modales de edición, selección, asignación y confirmación a frontend/src/features/nutrition. Sustituir la envoltura App, CSS global y datos volátiles.
- Para g y ml multiplicar nutrientes base por cantidad/100. Para unidades multiplicar por cantidad. Sumar ingredientes, redondear cada nutriente por comida al entero y sumar comidas para totales diarios. Conservar avisos de proteína baja y energía o grasas fuera de rango. Resolver textos y rangos desde el mismo perfil.
- Sumar cantidades semanales por ingrediente y calcular faltante como máximo entre cero y necesario menos disponible. Inventario inicialmente individual y manual. Lista calculada. Proteger referencias al archivar ingredientes. No reescribir consumos históricos al editar recetas.
- Objetivos nutricionales, umbrales de hábitos y reglas de 75 Hard tienen vigencias independientes. No convertir una edición nutricional en un cambio competitivo.

## Migración y recuperación

Con autorización, exportar y respaldar fuera del repositorio. Mapear Datos a hechos y movimientos, Metas a reglas vigentes, Plan y Checkpoints a calendario, catálogos e históricos a sus dominios. Conciliar Leaderboard y LeaderboardTotal sin importar sus totales como puntos extra. Migrar configuraciones personales y preservar referencias multimedia. Mantener agregados antiguos sin inventar sesiones o comidas. Revisar duplicados ambiguos. Ensayar dos veces, comparar recuentos y totales, probar restauración y seguir el corte de [ROADMAP](ROADMAP.md).

## Capacidad estimada para tres participantes

El ensayo [T-16](TESTING.md) añadió unos 26,5 MB en un año simulado sin archivos. Presupuestar 40–60 MB/año como margen inicial de planificación y revisar uso efectivo con los catálogos, índices, registros de Auth y ediciones reales. [Cuotas Free](https://supabase.com/pricing) consultadas el 2026-12-11. 500 MB de base por proyecto y 1 GB de archivos con cuota separada. Una imagen diaria por persona a 250 kB suma 273,75 MB anuales. La transferencia de imágenes también consume cuota.

Recomendación pendiente de decisión sobre archivos nuevos. Guardar solo referencias en PostgreSQL y evaluar [Storage privado](https://supabase.com/docs/guides/storage/buckets/fundamentals) con políticas por propietaria, compresión previa y URLs temporales. Conservar referencias de Cloudinary durante la transición. No migrar fotos existentes ni habilitar subidas reales en 3B.

### Etapa 3C · FQ-03-05 · Solo desarrollo

`tests/demo_auth.py` compila en una carpeta temporal con perfiles sintéticos mediante `tests/demo.py`. Sirve en 127.0.0.1:8081 con un hilo. `devAuth.jsx` controla el acceso a App, sin cambio de cuenta por URL ni selector. El arranque habitual y la demo de 8080 siguen separados. No usar estos servidores para producción.

`backend/supabase_dev.py` comparte el cliente HTTPS con la verificación 3B. Solo admite el proyecto de ensayo en los puntos de entrada y clave publicable. `backend/dev_sessions.py` añade POST /api/auth/login, GET /api/auth/session y POST /api/auth/logout. Valida origen en escrituras y comprueba UUID, correo confirmado y rol authenticated en la respuesta de Auth. Ver D-50 para revalidación. Cookie opaca HttpOnly SameSite Strict para /api, HTTP solo en loopback. Límite absoluto de una hora o el plazo inicial de Auth si es menor. La salida invalida la cookie en servidor y solicita [cierre local](https://supabase.com/docs/guides/auth/signout). No garantiza revocación inmediata del JWT.

Cada UUID recibe hojas ficticias y caché separadas. Se permiten lecturas seleccionadas y registro propio. El ranking es de muestra. Sin privilegios adicionales para admin, escritura de visión o fotos, consulta de perfiles SQL ni almacenamiento persistente. El resto del trabajo de permisos de datos sigue en FQ-03-01.

### 3D · FQ-03-06 · Registro persistente de ensayo

`tests/demo_db.py` reutiliza 3C con un único proceso e hilo en 8083. La entrada 3D y el laboratorio requieren `requirements-dev-db.txt`. Comprueba el proyecto, restringe el host al directo del proyecto o Session pooler de Supabase en 5432 con usuario ligado a la referencia y exige TLS verify-full. Credenciales interactivas. Ante pérdida de la conexión reiniciar el proceso. Referencias de [conexión](https://supabase.com/docs/guides/database/connecting-to-postgres) y [roles](https://supabase.com/docs/guides/database/postgres/roles).

`backend/dev_storage.py` abre una transacción por petición autenticada, comprueba el perfil antes de usar caché y revierte errores. `backend/repositories/dev_postgres.py` adapta Datos y Metas de hábitos para conservar la evaluación Python. Registra diario, hábitos, peso y cintura, revisiones de valores y movimientos de puntos por entrada. La interfaz temporal toma el día de Ciudad de México y PostgreSQL valida la zona de cada perfil. El día es único por participante. Rankings, plan, retos y logros siguen simulados. Una temporada borrador de ensayo 2026–2027 no configura la competición oficial.

**Configuración de ensayo ya aplicada en fitquest-dev.** `scripts/dev_storage.sql` es un lote separado y de uso único. Requiere los cuatro perfiles demo activos y ausencia de temporadas, hábitos y diarios. Crea fq_dev_app sin inicio de sesión, políticas RLS, catálogo de ensayo y objetivo de pasos de 3C por cuenta. El asistente configure_dev.py activa el rol en la misma transacción con un verificador SCRAM generado en el cliente. No aplicar el SQL por separado. El rol carece de DELETE y de acceso de escritura a perfiles. El permiso de bloqueo de temporada rechaza cambios de nombre. La identidad de transacción depende del servidor de confianza. Este rol nunca se entrega al navegador. No volver a ejecutar el ensayo inicial dev_privacy.sql tras introducir registros. Para retirar el acceso, detener la demo, deshabilitar el inicio de sesión del rol, comprobar que ya no hay sesiones y volver a 3C. No borrar el historial.

### Laboratorio persistente local · 2026-12-12

`tests/demo_local.py` controla un clúster de PostgreSQL 17 exclusivo de loopback en puerto dinámico dentro de `%LOCALAPPDATA%\FitQuest\demo-v3`. Solo usa identidades sintéticas de `tests/sql/bootstrap.sql`. Se genera una clave efímera del administrador para la inicialización. La usuaria elige la contraseña local del rol limitado. Los códigos de cuenta cambian al reiniciar. No utilizar este arranque fuera del laboratorio. No usar el directorio con versiones mayores de PostgreSQL distintas a la inicial.

El laboratorio instala los cuatro lotes base, perfiles de ensayo, dev_storage, dev_features, dev_modules, dev_hard75, dev_diary, dev_training y dev_training_sample. Solo dev_storage corresponde a la ampliación 3D de Supabase. La ampliación de desarrollo reutiliza fragmentos de los dos últimos lotes dentro de una migración con comprobaciones previas. El rol no administra perfiles. Las funciones de agregación con privilegios elevados fijan search_path, restringen ejecución al rol de ensayo y excluyen cuentas inactivas. No se publica el esquema.

| Área | Implementación de ensayo |
|---|---|
| API | backend/api/dev_features.py registra rutas protegidas en la instancia extendida. El UUID de la sesión determina la propietaria, incluso si el cuerpo incluye un alias. |
| Competición | GET /api/competition, /api/ranking, /api/retos, /api/logros-usuario y POST /api/claim. Pretemporada ficticia de 2026 y temporada 2027, cada una con seis intervalos y checkpoints. Suma desde point_events y cierre semanal sin reentrega automática. El catálogo es sintético. |
| Diario | GET/POST /api/diary. Cambios parciales con versión y bloqueo por fecha. Un valor nulo elimina la entrada y su efecto de hábito. Los borradores están en memoria por cuenta y día. |
| Deporte | GET/POST /api/training. Sustituir conserva la actividad prevista. Reprogramar mantiene el enlace anterior. Anular conserva la ejecución y recompone los agregados vigentes. |
| Nutrición | GET/POST /api/nutrition. El laboratorio toma el catálogo base de tests/meal_catalog.json, no las cantidades de despensa. El servidor calcula con decimales y redondea por receta. Consumo con copia de composición, independiente de ediciones posteriores. |
| Metas | GET/POST /api/goals. Grupos, historial, etapas, estados, privacidad y vínculos explícitos. El progreso de estas metas nunca crea eventos de puntos. |
| Interfaz y agenda | frontend/src/features y componentes existentes. GET/POST /api/vision admite texto en el laboratorio. GET /api/agenda consulta siete días. backend/services/reminders.py puede simular la reserva de un aviso en una prueba, sin transporte o tarea programada. |

Separación de arranques, pruebas y reversión en [TESTING](TESTING.md). No hay sincronización automática entre el laboratorio y Supabase.

### Desarrollo ampliado y ensayo de importación · 2026-12-12

La migración fitquest_dev_after_3d_calendar_diary_modules se generó con scripts/upgrade_dev.py y se aplicó una vez en fitquest-dev. Exige los perfiles ficticios de 3D, sin importaciones ni datos en módulos nuevos. Conserva los movimientos, archiva el calendario de ensayo de 2026, crea 2027 y carga el catálogo de referencia. El arranque con --extended usa el mismo servidor de desarrollo y habilita las vistas de laboratorio con contraseña de Auth. Sin la opción se conserva la interfaz 3D. Evitar ejecutar ambas sobre la misma sesión.

scripts/sheets_sample.py lee Datos con permisos de lectura de Sheets y metadatos de Drive. El adaptador de la aplicación no participa. En Windows se exportan temporalmente las raíces públicas del sistema para verificar TLS. El destino solo admite el clúster local descartable. No se trasladan nombres ni correos. La muestra usa claves por identidad ficticia, fecha y hábito, conserva valor, cumplimiento y puntos y rechaza cambios de huella. No sirve para sincronización entre instantáneas.

backend/services/discord_link.py ensaya códigos de un solo uso con caducidad de cinco minutos, una vinculación única y el servicio de diario compartido. El registro de vínculos requiere un acceso separado del rol de diario. El transporte de ensayo se describe en FQ-10. No hay conexión activa por defecto.

### 2026-12-13 · Diario y pruebas de integración

Los controles y Records.prepare leen frontend/src/config/recordLimits.json. Incluirlo al empaquetar Flask. Las validaciones se aplican a altas y cambios sin modificar el historial importado. Los recursos latinos variables de Inter, Space Grotesk y JetBrains Mono y sus licencias están en frontend/src/styles/fonts.

En modo ampliado, GET /api/fotos lista la cuenta activa. GET y POST /api/progress-photo/<día> comprueban sesión, identidad y fecha. El archivo se normaliza a JPEG con Pillow, sin metadatos, y se guarda por UUID fuera del repositorio. La galería usa %LOCALAPPDATA%/FitQuest/dev-photos para 8083 y demo-v3/photos dentro del área local para 8082. Los archivos no se cifran en disco ni se sincronizan. Solo usar imágenes ficticias. La API original de 75 Hard recibe también las marcas de foto mediante el adaptador de lectura.

dispatch_due requiere conexión del trabajador, consentimiento en notifications.discord, vínculo y transporte privado inyectado. Probado en instancia descartable. Sin programación ni conexión real al bot. Las reservas sin confirmación requieren revisión.

### Diario ampliado · 2026-12-14

[scripts/dev_diary.sql](../scripts/dev_diary.sql) se aplicó una vez en fitquest-dev. El laboratorio de 8082 se inicializa en demo-v3 y deja intactos demo-v1 y demo-v2, sin copiarlos. Para volver a la interfaz anterior, detener la demo y usar la versión anterior en su entorno compatible. Mantener las tablas y el historial. No volver a aplicar el lote ni usarlo en producción.

[diary_details.py](../backend/services/diary_details.py) lee el día, últimas mediciones anteriores, historial adicional, objetivos y preferencias con una consulta. El menú, las sesiones y las fotos tienen consultas independientes. GET y POST /api/habit-settings consultan y configuran diary_preferences con RLS desde Metas. El GET devuelve hábitos, reglas, revisión, límite diario y rangos nutricionales. Un cambio actualiza la configuración en la caché del diario de esa cuenta sin reemplazar sus borradores. daily_logs.details guarda bioimpedancia, análisis, valores personalizados y extras. POST /api/diary comprueba versión y guarda consumo y totales dentro de la misma transacción. Las sesiones y fotos conservan guardado independiente. El historial adicional se recupera completo para el ensayo. Evaluar paginación si crece el volumen.

### FQ-06-03 · Plan semanal

[scripts/dev_training.sql](../scripts/dev_training.sql) amplía training_phases con inicio, fin y archivo lógico y admite removed en planned_sessions. Las políticas del rol limitado usan el perfil de la transacción. [Datos de muestra](../scripts/dev_training_sample.sql) solo para demo1. Ambos lotes ya aplicados juntos en fitquest-dev. No repetir.

GET /api/training con week=1 devuelve actividades, fases y la semana de lunes a domingo de la fecha solicitada. La lectura diaria sigue sirviendo a Registro. POST añade createPhase, editPhase, removePhase, editPlan y removePlan. training.py serializa cambios del plan por cuenta y actualiza las sesiones pendientes y omitidas según las fechas. La reprogramación conserva detalles y referencia previa. Las sesiones retiradas quedan fuera del diario y la agenda. Para revertir la interfaz, detener el ensayo y recuperar la versión compatible en un entorno aislado. Preservar los datos de desarrollo y evitar ejecutar código antiguo sobre sesiones retiradas.

### Ajustes del diario · 2026-12-14

El campo existente daily_logs.details guarda overrides por nutriente, aparte de extra. El servidor recompone los totales y acepta correcciones explícitas, incluido cero. Registro usa la misma regla en la vista previa. POST /api/training admite outdoors para modificar la marca de una ejecución vigente de la cuenta y fecha seleccionadas, y recalcula el agregado. La interfaz agrupa plan y ejecución por planned_id. Sin migración.

### Cambio de cuenta y corrección de sesiones en el laboratorio ampliado

POST /api/auth/switch comprueba origen, cuenta actual, identidad administrativa y rol activo. Requiere autenticar el destino si aún no está vinculado a esa sesión de servidor (428). Flask conserva las sesiones verificadas en memoria, aplica el UUID de la cuenta activa a cada transacción y rechaza peticiones de otra cuenta. Salir cierra el conjunto. Al cambiar se recarga la aplicación para separar cachés. Solo se recupera la pestaña principal.

POST /api/training con editWorkout actualiza por cuenta, día, ejecución vigente y versión de los campos editables. Un conflicto devuelve 409. El estado de sustitución se calcula contra el plan original y se recalculan los agregados en la misma transacción. El cambio de exterior se conserva independientemente. Los borradores de sesión viven en memoria por cuenta y día. Sin cambios de esquema ni permisos.

La entrada ampliada inyecta [ejemplos visuales](../frontend/src/features/lab/examples.js) en Más. Logros agrega tarjetas de muestra a la respuesta y Timeline usa un recorrido de ejemplo solo cuando la respuesta de checkpoints es una lista vacía. Ninguno escribe en la API ni interviene en Inicio o en el cálculo de puntos. La barra lateral conserva una preferencia de presentación en el navegador.

### Actualización del laboratorio · 2026-12-14

- Sesiones. La aplicación usa concesiones de contraseña y [rotación de sesión de Supabase](https://supabase.com/docs/guides/auth/sessions) en servidor. Las verificaciones al consultar sesión, escribir, recuperar una cuenta vinculada o leer tras 30 s sustituyen el par en memoria. No se amplía la fecha límite. Solo se admite un proceso de un hilo. La cabecera X-FitQuest-Expires-In comunica los segundos restantes de la sesión más corta. Revisar [límites de Auth](https://supabase.com/docs/guides/auth/rate-limits) antes de ampliar la concurrencia.
- Las claves SWR incluyen la cuenta. En la interfaz ampliada api.js retira el parámetro user de la URL antes de transmitirla. Flask contrasta X-FitQuest-Account y las escrituras con la identidad activa y proporciona el filtro a vistas antiguas. La caché del servidor está separada por UUID. Las imágenes requieren sesión y un marcador opaco de vista. La ruta de enumeración devuelve 404 con sesión. La referencia de 1.0 y el verificador independiente de 3B conservan sus contratos.
- GET y POST /api/profile devuelven la vista propia y guardan preferencias de presentación y avisos. daily_goals conserva al final del array JSONB de diary_preferences una entrada interna _settings con perfil, revisión y reglas por fecha, separada de los hábitos de interfaz. Los cambios de hábitos bloquean perfil y día, validan el máximo y actualizan movimientos afectados desde hoy con scoring.evaluate. La fecha del registro determina la regla al editar días anteriores. No se duplican libros de puntos.
- No ejecutar una versión anterior de la interfaz ampliada contra preferencias ya actualizadas sin adaptar su lectura. El formato de compatibilidad evita migraciones de esquema durante el ensayo. Para producción revisar normalización de reglas, paginación del historial y almacenamiento privado de imágenes.
- Plan envía expectedStatus al editar un entrenamiento. Una sustitución se determina contra la ejecución conservada. El planificador de comidas abre un selector por posición y mantiene el contrato de planificación semanal. La disponibilidad real de Discord se detalla en [T-14](TESTING.md#discord-y-disparadores).

### Conciliación 3E · FQ-03-02

scripts/sheets_sample.py lee Datos, Logros, LogrosUsuario, Fotos y LeaderboardTotal con credenciales de solo lectura. scripts/history_rehearsal.py normaliza fechas, separa ausencia y cero, valida referencias y conserva las revisiones de D-52. Las cuentas se relacionan en memoria con UUID ficticios según el conjunto de nombres ordenado, solo para comparar la misma instantánea. Los logros usan códigos de ensayo y las fotos huellas de referencia. No se descargan imágenes ni se copian enlaces al destino. El catálogo sirve para validar claves. Los únicos puntos provienen de Datos.

tests/check_history.py aplica dos veces la instantánea a un clúster temporal, compara valores por perfil y día, revisiones, claves, movimientos y totales, prueba divergencias y restaura en otra base. La conexión exige un marcador de ensayo, rol y base locales. Las huellas dependen del mapa de esa instantánea. El ensayo no produce un paquete de migración a producción.

### Registro histórico · FQ-05-01/02

GET y POST /api/diary y las operaciones internas read_record y record de discord_link usan diary_details.journal. La identidad proviene de la sesión o del vínculo activo. El adaptador devuelve solo el día, versión y valores para uso privado. La transacción valida fecha ISO, día local, versión y límites antes de confirmar el cambio parcial, sus derivados y los desbloqueos. La ruta anterior /api/registro está bloqueada en modo ampliado. Planificar sesiones futuras sigue permitido.

Ante un 409, Registro conserva el borrador en memoria por cuenta y día. recoverDraft compara campos independientes con la copia de origen, permite actualizar la versión de forma explícita y requiere guardar de nuevo. Si hay conflicto directo o cambios compuestos, la recuperación se bloquea. El cliente solo envía día, cuenta, versión y cambios.

## Integración 6–10 · 2026-12-15

- FQ-06. La vista semanal devuelve la versión temporal de cada fila a partir de xmin. Las ediciones del panel diario y de fases envían expectedVersion y se comprueban bajo el bloqueo del plan. Un 409 recarga el plan. Las ejecuciones mantienen su versión propia.
- FQ-07. diary_preferences guarda meal_times por UUID de horario. nutrition.SLOT_TIME se comparte con reminders.agenda y conserva el horario inicial como valor por defecto. El guardado exige las posiciones de la propia cuenta. La edición de una receta conserva la copia de consumos anteriores.
- FQ-08. El cliente envía entry como UUID de intento para mediciones numéricas. Se compara el contenido al reintentar. Frecuencias deduplican el día y etapas actualizan su posición. Las metas personales siguen fuera del libro de puntos.
- FQ-09. Las fotos permanecen en el directorio privado configurado fuera de Git. La ruta exige sesión, perfil activo, fecha válida y ámbito de vista. La galería excluye enlaces y fechas futuras. No usar directorios de desarrollo para el corte.

### FQ-10 · Proceso independiente

scripts/discord_dev.py verifica la huella del proyecto de ensayo. Sin argumentos comprueba conexiones. La instalación crea fq_dev_discord y las tablas de scripts/dev_discord.sql. El usuario web fq_dev_app solo accede al vínculo mediante la función discord_settings. GET y POST /api/discord permiten consultar, canjear, habilitar, pausar y desvincular. Se bloquea la actuación desde un perfil delegado. Sin migración la sección se oculta y el resto de 8083 sigue disponible.

discord_commands.py recibe identidad y contenido desde discord_runtime.py. El proceso usa dos conexiones exclusivas. El rol de tareas gestiona códigos, agenda, publicaciones y reservas. El acceso al diario pasa por el rol limitado y el vínculo de la cuenta activa. Ejercicio por texto crea una sesión libre sin inventar RPE. Los criterios de ajustes se obtienen de profiles.settings.adjustments por hábito, con tipo y condición. Sin configuración no hay subida de meta.

El cliente admite un servidor y canales configurados. Comprueba pertenencia para mensajes directos. Usa una tarea al reconectar y consulta el horario cada 20 segundos. discord_runs reserva el ID del mensaje o la tarea por fecha y perfil. notification_deliveries conserva la reserva de cada comida o entrenamiento. El consentimiento global y la preferencia de categoría se vuelven a consultar antes de enviar. Las reservas sin confirmación se revisan manualmente. No hay recuperación de ventanas perdidas durante una parada prolongada. En producción revisar límites del rol, retención de reservas, supervisión, conectividad y política de recuperación.

FQ-09-02 · GET /api/hard75 admite configuración individual de inicio, estado y parámetros del reto si el rol dispone del permiso de lectura de scripts/dev_hard75_access.sql. El historial queda filtrado por fecha de inicio. La ausencia de configuración mantiene el comportamiento anterior de la demo. El lote no activa participantes.

## 2026-12-17 · Candidato de producción

La fábrica backend.release:create usa la API Flask ampliada y el cliente Auth con clave publicable. El directorio privado enlaza alias, UUID y correo. El navegador recibe solo alias permitidos y una cookie opaca Secure, HttpOnly y SameSite Strict. Un proceso mantiene sesiones de hasta una hora, con bloqueo por cookie. Cada solicitud abre su conexión bajo fq_app al necesitarla, activa la identidad en la transacción y cierra la conexión al salir. GET /healthz comprueba la conexión sin devolver datos. Las fotos requieren sesión y alcance individual por UUID. D-74 sustituye el directorio persistente en producción por un bucket privado. El adaptador local conserva compatibilidad con JPEG.

scripts/prepare_release.py une 001–004 y release/005_runtime.sql. release/006_calendar.sql depende de los perfiles. Se conservan los nombres internos de funciones dev_ y la clave de puntuación demo para que una corrección actualice el movimiento existente. fq_discord queda separado. scripts/release_import.py y release_aux.py operan en el clúster local de ensayo, con huellas de fuente y destino. El cliente aislado se compila mediante vite.release.config.js. [Operación y límites](PRODUCTION.md).

## Ensayo de transición 11B–E

scripts/release_audit.py contrasta el detalle con fórmulas de origen, objetivos y penalizaciones. legacy_archive conserva resúmenes y excepciones dentro del ensayo, con RLS y sin acceso de roles de aplicación. El identificador de un hito ambiguo se sustituye por una huella. El nombre original permanece en el origen. Los bingos vencidos conservan la instancia y su puntuación declarada sin crear casillas ni otorgar puntos. Los resultados individuales solo pueden derivarse de movimientos documentados.

scripts/release_media.py admite HTTPS de Cloudinary sin redirecciones. Genera copias JPEG sin metadatos y usa una huella del enlace para distinguir archivos del mismo día. Las fotos nuevas conservan la regla de una al día. Visión y galería sirven archivos únicamente con sesión, directorio del titular y alcance de la vista. El manifiesto de comprobación compara copias transformadas. No se garantiza identidad binaria con el original.

scripts/release_cutover.py usa COPY entre dos bases del clúster temporal. Comprueba catálogo y contenido por tabla. Durante la primera carga sin movimientos se suspende solo el disparador de avisos de cambio de ganadora, dentro de la transacción, para evitar avisos causados por el orden de importación. Se reactiva antes del commit. scripts/check_deployment.py verifica el cliente y permite controles graduales de configuración y WSGI. Ver [operación](PRODUCTION.md).

### 11C · Imágenes privadas y recuperación

En producción backend/photo_bucket.py accede a la [API de objetos privados](https://supabase.com/docs/guides/storage/serving/downloads) con JWT de la sesión activa. La API Flask valida cuenta, ámbito y fecha. [007_storage.sql](../release/007_storage.sql) aplica acceso por UUID de perfil activo y reserva la lectura de uso agregado para administración. Los nombres históricos llevan huella para conservar varias capturas al día. WebP limita el lado mayor a 1280 px y reduce calidad y dimensiones hasta 200000 bytes. La comparación solicita solo las fotos elegidas y no genera derivados adicionales. El procedimiento de copia, recuperación y límites está en [PRODUCTION](PRODUCTION.md).

### 11C · Recuperación por enlace

scripts/auth_link.py se ejecuta únicamente desde el equipo privado de administración. El enlace lleva la prueba de un solo uso en el fragmento que se elimina al cargar el cliente. La única entrega al servidor es por POST del formulario al mismo origen. Con la clave publicable se verifica la prueba en Auth, se contrasta la identidad confirmada con el directorio y el perfil activo y se actualiza la contraseña de esa sesión. No se inicia una sesión de FitQuest. Sin credencial administrativa en la aplicación desplegada. [Procedimiento](PRODUCTION.md).

### FQ-11-02 · Corte sobre perfiles existentes

El asistente restaura la copia en PostgreSQL temporal, compara identidades, calendario y comidas, y permite incorporar ajustes históricos. La transferencia bloquea las tablas de aplicación y comprueba su contenido. Storage se verifica por huella fuera de la transacción. Ver [operación y recuperación](PRODUCTION.md).

## Servicio publicado tras D-87

Waitress usa cuatro hilos y un grupo de una a cuatro conexiones. Cada petición devuelve su conexión al cerrar la transacción. La validación y renovación se serializan por cookie. El diario compacto separa el histórico de salud. Las preferencias personales y de publicaciones usan 008. El reinicio 009 es una operación puntual sobre el destino migrado.
