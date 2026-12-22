# Estado de FitQuest 2.0

**22 de diciembre de 2026 · FQ-11-03.** La titular confirmó acceso web y autorizó cambios, reinicio de logros sin retirar puntos y publicación por push de la rama 2.0. Preferencias y reinicio aplicados en Supabase. Implementación validada localmente según T-32 y D-87. Pendientes comprobación de la versión servida, rendimiento real, aceptación visual y operación de Discord y UptimeRobot. La administración edita entradas existentes, sin crear reglas nuevas.

## Historial de publicación

**22 de diciembre de 2026 · Corte 11D completado.** La administradora confirma ensayo, transacción y restauración final. T-28 confirma la carga en Supabase. Sheets queda congelado. No repetir la importación. 11E en curso, solo web. Directorio reducido y compilación listos. [Continuar en el paso 5](CORTE.md#5-configurar-el-servicio-existente-de-render). Ambos roles tienen LOGIN (T-30). La administradora informa que cambió las variables de entorno. El arranque informó de FQ_PUBLISHABLE_KEY ausente aunque figura en el panel según la administradora. Desplegar diagnóstico T-31 y confirmar archivos secretos. Pendientes despliegue, conexión, invitaciones, vinculación, aceptación de las titulares y UptimeRobot.

## Historial previo al corte

**2026-12-22 · 11C autorizada y en curso (D-72). 11B en revisión, 11D y 11E con autorización condicionada (D-80).** Destino confirmado mediante lectura. Storage privado, compresión, aviso y respaldo de aplicación implementados y ensayados localmente (D-74, [T-17](TESTING.md#media-11c)). La usuaria confirma captura, verificación y restauración local de la copia inicial tras la corrección [T-18](TESTING.md#roles-11c). Instalación 001–005 presente según [T-19](TESTING.md#instalacion-11c). No repetir el lote. Bucket privado y 007 verificados ([T-20](TESTING.md#storage-007)). [Recuperación manual probada con dobles](TESTING.md#recuperacion-11c). [Dos perfiles y 006 instalados](TESTING.md#perfiles-006). Cuentas pendientes de activación y prueba privada con 2.0. [Evidencia](TESTING.md#conciliacion-11b) y [procedimiento](PRODUCTION.md). Sheets y archivos de origen leídos sin cambios. La administradora ejecutó el lote en Supabase. Sin activación de Discord ni despliegue.

**Siguiente acción** · La administradora confirma la pausa Live en Render. Se retiraron las seis publicaciones vigentes tras respaldarlas (D-81). [T-24](TESTING.md#pausa-live) verifica cero vigentes y repetición del ensayo con imágenes. Preparar acceso privado y ensayar la restauración actual del destino antes de detener 1.0. Faltan congelación, respaldo completo, corte y validación privada. Discord 2.0 y envíos siguen apagados. Revisar Render y UptimeRobot al publicar.

**Arranque** · [Ensayo ampliado](TESTING.md#ensayo-ampliado) en 8083 con Supabase, laboratorio local en 8082 y 3C en 8081. No repetir la configuración, migración de desarrollo ni el ensayo inicial de 3D.

## Seguimiento

| Tarea | Entrega | Validación | Aprobación |
|---|---|---|---|
| FQ-00-01 | Requisitos y diseño consolidados | Revisión estática registrada en [TESTING](TESTING.md) | Alcance confirmado, diseño técnico propuesto |
| FQ-00-02 | Ocho documentos creados | T-00 superada | Creación autorizada, entrega por revisar |
| FQ-01-01 | [Referencia 1.0](BASELINE.md) completada | Rama y revisión estática | Aprobada |
| FQ-01-02 | Pruebas y demo aislada completadas | [13 casos y comprobación local](TESTING.md) | Aprobada |
| FQ-02-01 | Entradas y adaptador separados | Arranque, contratos y reconexión en [TESTING](TESTING.md) | Aprobada |
| FQ-02-02 | Puntuación, caché y dependencias reorganizadas | T-01 a T-04 en entorno aislado | Aprobada |
| FQ-03-03 | Diseño físico local completado | [Ensayo SQL](TESTING.md) superado | Aprobada |
| FQ-03-01 | Registro con Supabase de ensayo | T-05 confirmado con la usuaria y agregados | Desarrollo validado |
| FQ-03-04 | 3B, esquema y cuentas ficticias | Auth 4/4 y RLS simulado en desarrollo | Aprobada |
| FQ-03-05 | 3C, acceso web implementado en la demo aislada | [T-05](TESTING.md) local y conformidad general de la usuaria | Aprobada |
| FQ-03-06 | Asistente 3D y rol limitado | Ensayo confirmado y datos verificados antes y después de ampliar el esquema | Continuación autorizada |
| FQ-03-02 | 3E, historial de T-06 en PostgreSQL descartable | [605 hechos conciliados, 31 revisiones, una exclusión y restauración](TESTING.md#cierre-tecnico-3) | Aprobada para ensayo según D-52 |
| FQ-04-01/02 | Calendario y tablas de posiciones, servicios de retos, bingo, logros y cierre sobre catálogo ficticio | [T-07 y catálogos](TESTING.md#competicion-4), D-09 aprobada | En revisión |
| FQ-05-01/02 | Diario por fecha, hábitos configurables, Salud, resumen y controles de borrado estables | [T-08 ampliada](TESTING.md#registro-5) y T-13 locales. Pendiente transporte de Discord | En revisión |
| FQ-06-01/02/03 | Plan, ejecución y control de versiones de fases y sesiones | T-09 y T-13 locales | En revisión |
| FQ-07-01/02/03 | Catálogo, inventario, semana de 42 posiciones, horarios personales, objetivos, compras y consumo | T-10/11 locales, catálogo de referencia y agendas separadas | En revisión |
| FQ-08-01/02 | Cinco tipos de meta, historial, privacidad, vínculos y deduplicación | T-12 local | En revisión |
| FQ-09-01/02 | Perfil, navegación, galería privada, Visión, 75 Hard con soporte de configuración individual | T-05 y T-13 locales | En revisión |
| FQ-10-01/02 | Vinculación, comandos, diez horarios y avisos con consentimiento | T-14 con dos roles y transporte simulado | Pendiente instalación y validación externa |
| FQ-11-01/02 | Candidato y ensayo privado | T-15 parcial. Restauración en base local distinta y ensayo ampliado con excepciones | Producción intacta |

El almacenamiento operativo sigue en Sheets. Rama de revisión `fitquest/etapas-6-10`. No mezclar con main hasta la aprobación de la administradora. No hay despliegue desde esta rama.

## Verificación de etapas · 2026-12-15

Fracción de hitos con evidencia sobre los enumerados en cada fila, con el mismo peso por hito. Separa cobertura de aprobación y de esfuerzo restante. Las pruebas simuladas solo acreditan los hitos descritos como locales. Véanse [criterios originales](ROADMAP.md) y [evidencias](TESTING.md).

| Etapa | Hitos | Evidencia disponible | Falta verificar o ejecutar |
|---|---|---|---|
| 0 | 2/2 | Especificación y continuidad documental | Revisión continua |
| 1 | 2/2 | Referencia y regresión aislada | Aprobada |
| 2 | 2/2 | Separación de entradas y reglas compartidas | Aprobada |
| 3 | 6/6 | Esquema, cuentas de ensayo, persistencia limitada, muestra repetible, Auth actualizado y conciliación del historial T-06 | Aprobada. El corte y el resto de entidades de producción son de FQ-11 |
| 4 | 5/5 | Calendario, agregados, efectos únicos, paridad del catálogo y recálculo con historial | Revisión de la usuaria. Automatización real en etapa 10 |
| 5 | 4/5 | Edición, versiones, protección de borradores y recálculo verificados entre Flask y el adaptador vinculado | Paridad de canales reales pendiente de FQ-10-01 y autorización de prueba |
| 6 | 4/5 | Plan, correcciones concurrentes, reprogramaciones y ejecuciones en laboratorio | Recorrido con Auth real en 8083 |
| 7 | 4/5 | Nueve recetas, horarios personales, calendario completo, inventario y consumo | Aceptación del contenido y de la interfaz |
| 8 | 4/5 | Cinco tipos, presupuesto, consentimiento, reintentos y aislamiento | Aceptación del flujo en 8083 |
| 9 | 4/6 | Seis secciones, Perfil, 75 Hard, Visión y fotos locales | Archivos definitivos y revisión con Auth real |
| 10 | 4/5 | Vinculación, comandos, horarios y reservas en PostgreSQL temporal | Ensayo en Discord de desarrollo con permiso de envío |
| 11 | 1/4 | Restauración de muestra | Ensayo integral, corte y supervisión |

## Próximas acciones y bloqueos

1. Revisar 8083 y [PRODUCTION](PRODUCTION.md). Para Discord real se necesita autorización de instalación en desarrollo, servidor privado de pruebas y autorización de mensajes. Mientras tanto sigue pendiente el hito externo de etapa 5. No ejecutar bot.py para ensayar 2.0.
2. Para la etapa 11 faltan el mapa privado de identidades, datos de planificación, catálogos y demás hojas, archivos privados y ensayo de corte. Ver [procedimiento de producción](PRODUCTION.md).
3. Los 22 logros sin regla automática equivalente conservan su estado de referencia. Una automatización nueva requiere decisión funcional. Pendientes de etapas posteriores el bot real, archivos privados y corte. No archivar 2026 antes de su fin.


## Problemas conocidos y deuda

El laboratorio admite un solo proceso. El perfil y los datos de prueba de 75 Hard son ficticios. Sin envíos reales, almacenamiento de fotos en la nube, recuperación de la clave local ni sincronización del laboratorio local. Los borradores se conservan en memoria y se pierden al cerrar la página. El rol de ensayo y las vistas agregadas no están preparados para producción. Ver D-21 a D-24.

Hallazgos de la aplicación anterior que siguen siendo relevantes fuera del laboratorio

| Destino | Hallazgo de revisión estática |
|---|---|
| Etapas 3–4 | Persistencia y criterios divergentes de logros. Log antiguo eliminado del árbol de trabajo. Sigue presente en el historial de Git. |
| Etapa 3 | Cachés independientes entre procesos hasta expirar, lecturas completas de hojas, selector sin autenticación, carga de imágenes sin firma. |
| Etapas 4–5 | Fechas de 2026 fijas, UTC y hora local mezcladas, rachas sobre filas limitadas, inserciones duplicables y borradores que pueden cambiar de perfil o día. |
| Etapa 6 | Una fila de plan por día, duración agregada y comprobación de 75 Hard que no verifica duración individual. Caracterizar antes de alterar reglas. |
| Etapa 7 | Solo se conserva total histórico de comidas. HTML con estado volátil, objetivos inconsistentes y referencias frágiles al eliminar alimentos. |

Pospuestos según [SPECIFICATION](SPECIFICATION.md). La antigua propuesta de limitar Discord o añadir mecánicas quedó sustituida por D-03. La desviación de secuencia de esta sesión se registra en D-21.

## Bitácora

2026-12-11 · Consolidación de planificación y reglas de continuidad, D-01 a D-12. Sin cambios de aplicación ni servicios. En cada sesión añadir fecha, tareas, resultado, evidencia, decisiones, desviaciones motivadas y siguiente acción.

2026-12-11 · FQ-01-01 y FQ-01-02. D-13. Pruebas estándar en lugar de instalar herramientas y demo efímera para facilitar revisión sin datos reales. Se reprodujeron duplicados de registro y bingo vencido, criterios distintos de logros y ausencia de validación de duración en 75 Hard. Ver BASELINE. Sin cambios de producción.

2026-12-11 · FQ-02-01 y FQ-02-02. Referencia repetida antes del cambio, 23 operaciones API y ping comparados con 1.0. D-14 y D-15. Se conserva el arranque combinado por compatibilidad. Se corrigió el filtro de participante de latest al aislar cachés. Sin acceso a Sheets o Discord reales. Resultados y límites en TESTING.

2026-12-11 · Etapa 2 aprobada. Bloque local 3A, D-16 y D-17. Cuatro migraciones probadas con clúster temporal y Auth simulado. Sin leer ni modificar Sheets. Se usó SQL transaccional directo para evitar introducir un ORM antes del adaptador. Detalles y límites en TESTING.

2026-12-11 · Etapa 3B, FQ-03-01. D-18. Preparación y medición T-16 para tres participantes. El conector de Supabase está disponible en el catálogo pero no instalado. Ninguna operación remota. Al retomar verificar el destino antes de aplicar migraciones y probar Auth y RLS. FQ-03-02 sigue fuera del alcance autorizado.

2026-12-11 · FQ-03-01. Supabase ya figura instalado, pero esta sesión no dispone de operaciones del conector ni conexión PostgreSQL al proyecto. Solicitar la fila de la consulta [previa](../scripts/supabase_preflight.sql) en fitquest-dev. No aplicar nada a fitquest. D-18 sin cambios.
2026-12-11 · FQ-03-01. Verificación previa comunicada por la usuaria en fitquest-dev. Falta habilitar btree_gist en extensions y verificar antes del lote. Sin acceso remoto desde Codex.

2026-12-11 · FQ-03-01. La usuaria confirmó btree_gist 1.7 en extensions. Lote inicial generado y probado localmente. Esperar verificación en el panel de fitquest-dev antes de probar Auth. Sin acceso directo a Supabase desde esta sesión.
2026-12-11 · FQ-03-01. La usuaria informó ejecución del lote sin errores. No repetir el lote. Siguiente paso en fitquest-dev, cuatro identidades sintéticas mediante Auth, asignación de perfiles y pruebas de sesión y permisos. Sin conexión remota directa desde Codex.
2026-12-11 · FQ-03-01. Cuatro cuentas Auth creadas según la usuaria. Pendiente ejecutar scripts/dev_profiles.sql en fitquest-dev y comprobar sesiones y permisos remotos.
2026-12-11 · La usuaria confirmó el paso de perfiles. Ensayo de privacidad preparado y validado localmente. Pendiente resultado del panel.

2026-12-11 · FQ-03-01. El panel devolvió 23514 en el ensayo de privacidad. Corrección local validada. Repetir solo scripts/dev_privacy.sql en desarrollo. MCP pendiente.

2026-12-11 · FQ-03-01. Ensayo SQL de privacidad superado según la usuaria. Pendiente conexión MCP de lectura y validación de sesiones Auth.

2026-12-11 · FQ-03-01. MCP de desarrollo configurado en lectura. OAuth bloqueado al decodificar metadatos. Reintentar desde otra red y verificar la sesión.

2026-12-11 · FQ-03-01. Probar OAuth con cabecera temporal gzip. Sigue pendiente la conexión.

2026-12-11 · FQ-03-01. OAuth MCP sigue bloqueado tras probar gzip. El ensayo de sesiones Auth es independiente.

2026-12-11 · FQ-03-01. MCP pospuesto por indicación de la usuaria. Ensayo local de Auth preparado y probado con dobles. Pendientes ejecución manual en desarrollo, sesión inválida e integración.

2026-12-11 · FQ-03-01. La usuaria reportó 4/4 OK en fitquest-dev. Validación inicial de 3B lista para revisión. Sin aprobación de integración, producción ni migración real.

2026-12-11 · 3B aprobada. 3C implementada y probada con dobles, sin credenciales disponibles para el recorrido web remoto. Los registros de la demo se pierden al detenerla. No iniciar otra etapa.

2026-12-11 · 3C aprobada. Inicio de 3D con datos ficticios. Solo PostgreSQL temporal y entorno virtual local modificados además del código y documentación. Sin cambios en servicios externos. Sigue pendiente validar la conexión TLS del equipo y el rol en desarrollo.

2026-12-12 · Se avanzó localmente por falta de conexión autenticada. Se comprobaron la compilación, regresiones, SQL, reinicio de PostgreSQL y navegación en Chrome a dos anchos. El proyecto remoto no cambió durante este trabajo. Pendiente revisión de la usuaria.

2026-12-12 · FQ-03-06. La usuaria encontró OperationalError. Estado remoto desconocido. Primero ejecutar scripts/configure_dev.py --check y consultar fase o estado del rol antes de reanudar.

2026-12-12 · FQ-03-06. El conector confirmó 45 tablas y ausencia de fq_dev_app. Pendiente configurar 3D y validar TLS desde Flask.

2026-12-12 · FQ-03-06. La usuaria confirmó que obtuvo el certificado. Pendiente probar --check con la ruta real y configurar el rol en la terminal privada.

2026-12-12 · FQ-03-06. Configuración confirmada por la usuaria y el conector. El conector no puede asumir el rol limitado. Siguiente paso en TESTING, T-05 interactiva. Sin migración real.

2026-12-12 · FQ-03-06 verificada. FQ-03-02 y FQ-11-01 parciales. Se habilitó el arranque ampliado en 8083. La siguiente validación requiere entrada privada de la clave del rol en la terminal. Ver T-05 a T-15.

2026-12-13 · Continuación autorizada. Se interpretó la petición incompleta de Salud como controles editables y foto de progreso. Los límites excepto agua son propuestas técnicas en revisión. Pruebas y alcance en [TESTING](TESTING.md). Producción intacta. No se modificaron las hojas ni se enviaron mensajes. Pendientes D-09, diferencias de importación, paridad del catálogo, bot real y archivos privados de producción.

2026-12-14 · FQ-06-02 y FQ-09-02. Cambio de cuenta y edición de tarjetas solicitados, implementados y verificados en local ([TESTING](TESTING.md)). La verificación inicial de cada identidad mantiene la privacidad según D-42. Pendiente revisión de la usuaria tras reiniciar el ensayo ampliado. Sin bloqueo local ni migración adicional. Sin cambios externos.

2026-12-14 · FQ-05-02, FQ-07-03 y FQ-08-01. Solicitados y aplicados los ajustes de comidas, totales, composición corporal, hábitos y sueño. Validación local en [TESTING](TESTING.md). [D-44 y D-45](DECISIONS.md) pendientes de revisión de la usuaria en 8083 tras reiniciar. Sin bloqueos locales, migraciones ni cambios externos. Se conservan los pendientes del corte.

2026-12-14 · FQ-06-03, FQ-09-02 y FQ-04-02. Ajustes visuales solicitados y validados en el laboratorio ([TESTING](TESTING.md)). Pendiente revisión en 8083. Se consultó la estructura de Sheets y el conteo de puntos de Metas con permiso de lectura, sin consultar Datos ni modificar servicios. Sin bloqueo técnico local. Antes de implementar el rediseño de Perfil o Metas, acordar los cambios de [ROADMAP](ROADMAP.md), en especial la autoridad para asignar puntos y la frecuencia admitida. Gamificación intacta.

2026-12-14 · FQ-03-05, FQ-05-02 y FQ-06 a FQ-10. Aprobado el alcance de Perfil, Metas y el máximo diario. Cambios implementados y evaluados localmente, sin aprobación de entrega. D-48 a D-51 sustituyen la discusión anterior. Evidencia en T-05, T-08 a T-14 y T-17. La cuenta del bot respondió a una lectura autenticada sin iniciar el cliente ni enviar mensajes. Falta validar la rotación con Auth en la entrada ampliada. La verificación de etapas no autoriza migrar, publicar ni activar servicios. Sin escrituras en Sheets ni producción.

2026-12-14 · FQ-03-01/02/05. Interfaz aceptada provisionalmente. Se completaron el recorrido de sesión y la conciliación de los registros históricos de T-06, con autorización ampliada de solo lectura. La decisión D-52 sustituye el aislamiento inicial de duplicados de Datos para este ensayo. El resultado conserva el orden de clasificación y todas las diferencias quedan explicadas. No hay importación persistente ni bloqueo técnico para revisar la etapa. Ver T-05 y T-06. No se inició otra etapa.

2026-12-21 · FQ-11-01 sigue sin iniciar. Consulta sobre el SQL generado. Pendiente resolver los dos hitos de 11B y autorizar infraestructura. Sin cambios de entrega.

2026-12-21 · FQ-11-01 · 11A con revisión visual favorable y recursos comprobados según la usuaria (T-15). ROADMAP mantiene pendiente el cargador definitivo. 11B sigue con las excepciones indicadas al inicio. Sin cambio de autorización.

2026-12-21 · FQ-11-01 · Decisión D-70 y orientación documental de 11C. Sin autorización de infraestructura ni cambio de código. ROADMAP menciona el cargador en 11A y PRODUCTION sitúa la transferencia real en 11D. Aclarar la atribución al revisar la entrega. Mantener los controles previos al corte.

2026-12-21 · FQ-11-01 · fitquest ya existe en Free según la usuaria (D-71). Pendiente autorización de 11C para verificar consumo, configuración y recuperación. Sin cambios de infraestructura ni entrega.

2026-12-21 · FQ-11-01 · Tres revisiones de panel comunicadas por la usuaria (T-15). Pendientes versión, esquema de extensión, ausencia de objetos previos, recuperación y alojamiento. Sin autorización adicional ni despliegue.

2026-12-21 · FQ-11-01 · Comprobación inicial de PostgreSQL favorable según la usuaria (T-15). Pendiente autorización para iniciar 11C, preparar respaldo externo y verificar restauración. Sin instalación ni despliegue.

2026-12-21 · FQ-11-01 · D-72 sustituye la espera de autorización de 11C. T-15 favorable en local. El conector SQL no exporta respaldos y falta conexión privada de instalación para pg_dump. Revisar alternativa al disco efímero antes de aplicar cambios. Sin escrituras remotas.

2026-12-21 · FQ-11-01 · 11C en curso. Estimación de capacidad sin cambios en imágenes o servicios. Pendiente concretar frecuencia de subida y validar tamaño y calidad antes de decidir almacenamiento.

2026-12-21 · FQ-11-01 · 11C en curso. D-73 fija el umbral de capacidad. Pendiente integrar la medición del uso y probar la alerta con el almacenamiento elegido. Sin cambios en servicios ni código.

2026-12-22 · FQ-11-01 en curso. Implementación local autorizada por D-74 verificada en T-17. Sin datos reales migrados, escrituras remotas, despliegue ni Discord. Siguiente acción en [PRODUCTION](PRODUCTION.md) con copia inicial en almacenamiento privado cifrado y prueba de recuperación. Se conserva la revisión final de Render y UptimeRobot.

2026-12-22 · 11C · FQ-11-01. Añadida preparación de conexión al procedimiento de copia. Pendientes credencial local y ruta cifrada. Sin cambios remotos.

2026-12-22 · FQ-11-01. Corrección local de restore probada con permisos sintéticos. La copia privada sigue pendiente de reintento por la usuaria. Sin cambios en Supabase.

2026-12-22 · 11C · FQ-11-01. Reintento correcto comunicado por la usuaria. Pendiente instalación administrativa de 001–005. No repetir la instalación durante el corte. La recuperación integral de plataforma sigue pendiente antes del corte.

2026-12-22 · FQ-11-01. Se informó 42P01 al ejecutar SQL. Esquema confirmado por lectura. Pendiente identificar la sentencia exacta si persiste. Corregido el formulario transitorio de F5 y probado en Chrome. Git verificado sin commit, push ni merge. Siguiente acción según PRODUCTION, preparar el bucket privado y validar permisos.

2026-12-22 · FQ-11-01 · D-75. Código y pruebas subidos a la rama de revisión en tres commits. Sin merge a main. Continúa 11C. Verificar primero el bucket y después aplicar 007. Reservar 006 para perfiles y calendario revisados. No repetir 001–005.

2026-12-22 · 11C en curso. D-76 y T-20. Instalado 007 sin carga de archivos. Siguiente paso preparar SMTP, URL e invitaciones, validar mapa con Auth y perfiles. Comprobar calendario, altas y franjas antes de 006. Sin migración real, publicación ni Discord.

2026-12-22 · 11C · La usuaria confirma el subdominio de Render para 1.0. Pendiente verificar el destino de activación en 2.0, decidir la entrega de invitaciones y probar la creación de contraseña antes de invitar. Sin cambios de servicios.

2026-12-22 · FQ-11-01. D-77 implementada en local y ensayada en T-21. Dos cuentas previstas, sin guardar datos personales en Git. Siguiente paso coordinar altas de Auth, mapa privado, perfiles y disponibilidad de 2.0 antes de distribuir enlaces. Pendiente prueba real. Sin activar servicios.

2026-12-22 · FQ-11-01 · La administradora identificó a las titulares de las dos cuentas históricas. Pendiente cotejar los valores completos de Datos con el mapa privado y los UUID de Auth. Sin altas ni envíos.

2026-12-22 · 11C · Preparación de cuentas disponible mediante --prepare. Última consulta de lectura sin altas ni perfiles. Siguiente acción local de administración y verificación de cuentas antes de 006.

2026-12-22 · FQ-11-01 · Instalación de perfiles y calendario autorizada por D-76 tras validar el mapa y D-79. Ver T-22. Sin transferencia histórica, envíos ni publicación. Mantener el origen vigente hasta aprobación de 11D.
