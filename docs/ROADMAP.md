# Plan de ejecución

P0 identifica base y salida crítica. P1 identifica alcance principal de 2.0. El orden indica dependencias de trabajo, no autorización. Detenerse en cada cierre salvo autorización explícita de varias etapas. La ejecución en laboratorio no acredita la aceptación remota. Ver [estado](PROGRESS.md) y [pruebas](TESTING.md). Las tareas de cada fila comparten los criterios de su etapa y exigen además su entregable individual.

| Etapa y prioridad | Tareas y objetivo | Depende de | Componentes | Aceptación y pruebas |
|---|---|---|---|---|
| 0 · P0 | FQ-00-01 revisar fuentes y consolidar planificación. FQ-00-02 establecer continuidad documental. | Autorización documental | AGENTS.md y docs | Ocho archivos, referencias válidas, estado y permisos explícitos. T-00 |
| 1 · P0 | FQ-01-01 documentar referencia recuperable, versiones, contratos, comandos y reglas. FQ-01-02 aislar dependencias y caracterizar comportamiento con datos sintéticos. | 0 y autorización expresa | Módulos Python actuales, hard75.js, tests, docs | Pruebas locales reproducibles sin escrituras reales, discrepancias identificadas y sin cambiar mecánicas. T-01 a T-03 |
| 2 · P0 | FQ-02-01 separar Flask, bot y adaptador Sheets. FQ-02-02 extraer reglas compartidas, corregir caché y ordenar dependencias. | 1 | keep_alive.py, bot.py, config.py, sheets.py, tasks.py, requirements.txt, backend | Arranque independiente, contratos conservados, reglas equivalentes y tareas únicas. T-01 a T-04 |
| 3 · P0 | FQ-03-01 preparar esquema, roles, autenticación y permisos. FQ-03-02 ensayar importación y conciliar datos. | 2 para diseño local. 3B y 3C aprobadas. 3D verificada. Historial T-06 de solo lectura autorizado para ensayo local | migrations, scripts/sheets_sample.py, backend/auth, repositories, App.jsx, api.js, userProfiles.json | Cuatro cuentas aisladas, segunda importación sin duplicados, diferencias explicadas y origen intacto. T-05, T-06 |
| 4 · P0 | FQ-04-01 archivar 2026 y configurar temporada y periodos. FQ-04-02 migrar reglas, puntos, clasificaciones, logros, bingo, premios y castigos. | 3 y D-09 para resultados cerrados | leaderboard.py, retos.py, logros.py, ajustes.py, servicios, constants.js, Inicio.jsx, Mas.jsx | Paridad de resultados, un efecto por origen y suma anual correcta sin reinicios personales. T-01 a T-03, T-07 |
| 5 · P0 | FQ-05-01 recuperar y corregir diarios por fecha. FQ-05-02 separar categorías, proteger borradores y recalcular efectos. | 4 | Registro.jsx, CSS, useApi.js, servicios de registro y puntos | Edición sin duplicar, sin mezcla de cuentas y bloqueo futuro en todos los canales. T-08 |
| 6 · P1 | FQ-06-01 catálogo, iconos y sesiones previstas. FQ-06-02 registrar ejecuciones libres y vinculadas conservando agregados. | 5 | Plan.jsx, Registro.jsx, Icon.jsx, training, hard75.js | Varias sesiones por día, sustitución y reprogramación trazables, puntuación equivalente. T-03, T-09 |
| 7 · P1 | FQ-07-01 extraer componentes y cálculos del HTML. FQ-07-02 persistir catálogo e inventario. FQ-07-03 integrar semana, objetivos, compras y consumo en grid. | 5 y original disponible | features/nutrition, Plan.jsx, Registro.jsx, API nutricional | Cuatro vistas, cálculos de referencia, persistencia y objetivos independientes. T-10, T-11 |
| 8 · P1 | FQ-08-01 incorporar grupos, cinco tipos e historial. FQ-08-02 aplicar privacidad y vínculos explícitos. | 3 y 5 | Mas.jsx, features/goals, API de metas | Progreso correcto y privacidad sin puntos automáticos. T-12 |
| 9 · P1 | FQ-09-01 convertir Insights en Perfil y actualizar navegación. FQ-09-02 integrar Salud, Visión, Inicio, fotos y pestaña 75 Hard. | 4–8 | App.jsx, screens, layout, Hard75.jsx, cloudinary.js | Seis secciones adaptables, historial, gráficas y fotos protegidas. T-05, T-13 |
| 10 · P1 | FQ-10-01 vincular cuentas y conservar comandos. FQ-10-02 programar avisos y resúmenes con deduplicación. | 3–7 | bot.py, tasks.py, discord_bot, notificaciones | Comandos equivalentes y mensajes pertinentes sin repeticiones. T-04, T-14 |
| 11 · P0 | FQ-11-01 ensayar restauración y conciliación final. FQ-11-02 ejecutar corte autorizado, supervisar y documentar operación. | 1–10 y autorización de producción | Migraciones, configuración de despliegue y documentación operativa | Regresión completa, restauración demostrada, historial conciliado y cero discrepancias críticas abiertas. T-01 a T-15 |

## Subtareas de etapa 3

- FQ-03-03 · P0, parte de FQ-03-01. Diseño SQL local tras etapa 2. Aceptar al poder aplicar y revertir el lote en una instancia descartable, verificar restricciones y ensayar aislamiento con cuatro identidades simuladas.
- 3B · FQ-03-04 · P0, parte de FQ-03-01. Tras 3A, validar lote de desarrollo, cuatro cuentas ficticias y políticas simuladas. Aprobada con T-05 parcial y T-16.
- 3C · FQ-03-05 · P0, parte de FQ-03-01. Depende de 3B. Integrar Supabase Auth en Flask y React mediante una entrada de desarrollo aislada. Sustituir el selector en esa entrada, validar identidad, recarga, salida, caducidad y separación de caché. Componentes en [ARCHITECTURE](ARCHITECTURE.md). Aceptación con regresiones y recorrido de [T-05](TESTING.md) confirmado en navegador con fitquest-dev, incluidos rechazos anónimos y cruzados. Riesgo de mezclar sesiones. Revertir deteniendo 8081 y usando la demo previa. Sin cambios en servicios.
- 3D · FQ-03-06 · P0, tras 3C. Persistir Registro mediante Flask y PostgreSQL limitado en desarrollo. Verificar perfil activo, aislamiento por UUID, atomicidad, repetición, edición y recuperación tras reiniciar. Componentes y permisos en [ARCHITECTURE](ARCHITECTURE.md). Aceptación con T-05 local y ensayo equivalente con Auth y base de fitquest-dev tras confirmación. Riesgo de permisos excesivos o conexión errónea. Reversión operativa al detener 3D, bloquear el rol y usar la entrada 3C sin borrar datos.
- FQ-03-01 continúa hasta confirmar los permisos y la integración remota. FQ-03-02 exige repetir la importación y conciliar datos. La prueba de claves únicas por sí sola no cierra estas tareas.

## Continuación autorizada · 2026-12-12

Autorizado continuar las etapas pendientes, incluida muestra de migración y restauración. Se mantienen dependencias para aceptación y corte. Ver [estado](PROGRESS.md).

- 3E · FQ-03-02 · P0. Tras 3D, importar muestra con scripts/sheets_sample.py, conciliar dos veces, detectar conflictos y restaurar. No trasladar datos reales al entorno ficticio. Ampliado el 14 de diciembre al historial de T-06. Ver [evidencia](TESTING.md#cierre-tecnico-3). La transición integral a producción corresponde a FQ-11-01/02.
- FQ-04-01/02 y FQ-05-01/02 pueden probarse sobre las migraciones y perfiles descartables. Aplicar D-09 sin publicar clasificaciones oficiales ni emitir premios reales. FQ-06-01/02 aprovechan el registro y la identidad local.
- FQ-07-01/02/03 tienen disponible el HTML y el diario local. FQ-08-01/02 usan la identidad, el diario y la referencia de retos del laboratorio. Ninguno requiere resolver D-09 ni consultar Sheets.
- FQ-04 a FQ-09 pueden ensayarse con Supabase de desarrollo. FQ-10 usa dobles de transporte. FQ-11-01 incluye restauración de muestra, FQ-11-02 queda reservado para la usuaria.

## Riesgos y reversión prevista

| Etapa | Riesgo principal | Recuperación |
|---|---|---|
| 1 | Importaciones con efectos externos | Aislar antes de importar. Retirar solo cambios propios de pruebas usando la referencia inicial. |
| 2 | Ruptura de contratos o tareas duplicadas | Restaurar entradas anteriores y adaptador Sheets. |
| 3 | Permisos o correspondencias erróneas | Aislar entorno de ensayo, volver al adaptador anterior y restaurar copia de prueba. |
| 4 | Desfase de fechas o puntos | Desactivar consultas nuevas y conservar movimientos para conciliación. |
| 5 | Doble guardado o pérdida de borradores | Restaurar vista anterior con adaptador compatible y preservar revisiones. |
| 6 | Contar dos veces una actividad | Mostrar agregados anteriores conservando sesiones. |
| 7 | Redondeo o referencias rotas | Aislar módulo, conservar sus datos y el original. |
| 8 | Filtración o puntuación accidental | Ocultar objetivos nuevos y comprobar movimientos. |
| 9 | Privacidad o navegación rota | Restaurar rutas anteriores compatibles y restringir acceso afectado. |
| 10 | Envíos repetidos | Pausar tareas nuevas y reactivar únicamente comandos compatibles. |
| 11 | Escrituras durante transición | Respaldar y pausar escrituras antes del corte. Si ya hubo datos nuevos, conciliarlos antes de volver o usar una versión compatible con PostgreSQL. |

## Revisión del 13 de diciembre de 2026

FQ-05-01/02 y FQ-09-02 amplían T-08/T-13 con controles originales, rueda por campo, rechazo de valores fuera de rango, ejemplo activo de 75 Hard y aislamiento de fotos. FQ-10-02 requiere T-14 con consentimiento, ausencia de duplicados y tratamiento de entregas inciertas. La conciliación ampliada queda dentro de FQ-03-02 y FQ-11-01. No cambia la reserva del corte.

2026-12-14 · FQ-04-01 y FQ-09-02 incluyen la pretemporada y la semana interactiva. FQ-05-01/02, FQ-06-02 y FQ-07-03 incorporan las mejoras de [Inicio y Registro](SPECIFICATION.md) con validación T-07 a T-11 y T-13. Pendiente revisión de interfaz, sin cambio de alcance para producción.

### Revisión del 14 de diciembre · Plan y navegación

FQ-06-03 · P1 · Depende de FQ-06-01/02. Fases por fecha y edición de sesiones en Plan, con selección de semana y día. T-09 y T-13 deben comprobar conservación de ejecuciones, aislamiento, validación de intervalos y continuidad al regresar a Registro. FQ-08-01 y FQ-09-02 incorporan los ajustes visuales en Metas, clasificación, Visión e identidad activa.

### Perfil · 20 mejoras autorizadas para FQ-09-01

| Área | Ideas en orden sugerido dentro de cada área |
|---|---|
| Vista general | 1. Elegir las cuatro métricas de cabecera. 2. Mostrar fecha y diferencia frente a la lectura anterior. 3. Unificar filtros por semana, bimestre, temporada o rango libre. 4. Comparar el rango con el anterior, indicando cuántos días tienen datos. |
| Salud privada | 5. Alternar mediciones y promedio móvil de siete días. 6. Graficar cada métrica de bioimpedancia. 7. Comparar análisis por nombre, fecha y unidad compatible. 8. Comparar dos fotos privadas por fecha. |
| Entrenamiento | 9. Contrastar plan y ejecución por fase. 10. Desglosar minutos por deporte. 11. Mostrar marcas personales por actividad y distancia. 12. Revisar la evolución del esfuerzo percibido junto a la duración. |
| Hábitos y nutrición | 13. Elegir hábitos para el mapa de calor, incluidos los propios. 14. Separar días sin dato de metas incumplidas. 15. Mostrar días dentro del rango personal de macros. 16. Comparar descanso y actividad del día siguiente sin inferir causalidad. |
| Historial y control | 17. Abrir Registro desde un punto de una gráfica. 18. Ver la evolución del puesto por bimestre. 19. Fijar metas personales y su progreso en Perfil. 20. Previsualizar y elegir qué datos incluir en el reporte antes de compartirlo. |

### 2026-12-14 · Revisión autorizada

- FQ-08-01/02 y FQ-05-02 · P1. Restaurar filas de Metas, filtrar por periodo o fase y acceder al historial en Perfil. Validar D-48 en T-08 y T-12, con vigencia desde el cambio, total de 100, advertencia inferior y bloqueo superior.
- FQ-06-03 y FQ-07-03 · P1. Editar por sesión solo desde el detalle diario. T-09 a T-11 y T-13 deben cubrir días con varias sesiones y planificación de comidas sin desplazamiento horizontal.
- FQ-09-01/02 · P1. Las mejoras de la tabla se integran en los cinco apartados de Perfil. T-13 y T-17 comprueban filtros, configuración, comparaciones, reporte y privacidad. Pendiente revisión de experiencia con datos ficticios en desarrollo.
- FQ-03-05 · P0. T-05 debe comprobar caducidad y separación de cuentas sin identificadores en URL. Recorrido confirmado con Auth en 8083. Ver D-53.
- FQ-10-01/02 · P1. La matriz T-14 enumera las interacciones y horarios que deben conservarse. La consulta de acceso no acredita paridad de ejecución. Mantener bloqueados los envíos reales hasta autorización.

2026-12-14 · FQ-04-01/02 entregadas para revisión según D-54 a D-56. [Evidencias T-07](TESTING.md#competicion-4). Archivo condicionado al fin de temporada. Programar la ejecución real y validar Discord corresponde a FQ-10. Importar identidades, catálogos y desbloqueos reales corresponde a FQ-11.

2026-12-15 · FQ-05-01/02 · [T-08 ampliada](TESTING.md#registro-5) superada en laboratorio. La comprobación de canales reales permanece abierta junto con T-14 hasta conectar el bot a PostgreSQL en FQ-10-01 y autorizar el ensayo. Reversión local mediante la vista y el adaptador anteriores, tras guardar o descartar los borradores. Sin migración de esquema.

2026-12-15 · D-59 autoriza ejecutar conjuntamente 6–10. [T-09 a T-14](TESTING.md#revision-6-10) cubren la entrega local. Para aceptación externa quedan revisar el recorrido en 8083, instalar la ampliación aprobada en desarrollo cuando se autorice, validar el bot en un servidor exclusivo de pruebas y confirmar la distribución privada de mensajes. FQ-11 permanece pendiente de aprobación conforme a [PRODUCTION](PRODUCTION.md).

### 2026-12-17 · FQ-11-01/02 · P0

Autorizadas 11A y 11B según D-64 e infraestructura 11C según D-72. [Procedimientos y reversión](PRODUCTION.md). [Evidencia](TESTING.md#ensayo-11).

| Bloque | Dependencia y trabajos | Criterio y estado |
|---|---|---|
| FQ-11-01 · 11A | Base 1–10. release/, backend/release.py, cliente e importador | Esquema reversible, servidor aislado, interfaz sin ejemplos e importación reproducible. Probado localmente. Pendiente cargador definitivo y revisión |
| FQ-11-01 · 11B | 11A y lectura autorizada. Conciliar, repetir y restaurar | [Ensayo local verificado](TESTING.md#conciliacion-11b). [Mapa y exclusiones probados](TESTING.md#perfiles-006). [Cero vigentes](TESTING.md#pausa-live). Pendiente aceptación |
| FQ-11-01 · 11C | Administradora, proyecto, Auth y alojamiento | En curso. Destino comprobado y [ensayo de Storage y copias](TESTING.md#media-11c) superado en local. [Copia inicial restaurada localmente](TESTING.md#roles-11c). [Esquema y roles sin LOGIN verificados](TESTING.md#instalacion-11c). [007 instalado](TESTING.md#storage-007). [Recuperación local probada](TESTING.md#recuperacion-11c). [Perfiles y 006 instalados](TESTING.md#perfiles-006). Pendientes alojamiento, activaciones y prueba por cuenta |
| FQ-11-02 · 11D | Corte condicionado por D-80 tras aceptación 11A–C | Corte completado. Restauración confirmada y conteos verificados (T-28). Pendiente aceptación funcional en 11E |
| FQ-11-02 · 11E | Web y Discord tras 11D y validación privada (D-86) | Cliente y sondeo WSGI locales probados. Pendientes alojamiento, HTTPS y única fuente de escritura |

## FQ-11-03 · Ajustes tras el corte

Sesión, tiempos de Registro, configuración personal, administración, fotos y nuevo ciclo de logros. D-87 y T-32. Pendiente aceptación en el servicio publicado.
