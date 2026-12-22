# Registro de decisiones

Fecha de consolidación en el repositorio, 2026-12-11. Confirmada indica acuerdo funcional. Propuesta indica criterio de implementación sujeto a revisión. Ninguna fila autoriza avanzar de etapa.

| ID | Fecha | Estado | Decisión y justificación | Alternativa considerada |
|---|---|---|---|---|
| D-01 | 2026-12-11 | Confirmada | Evolución parcial de React/JSX y Flask modular para reutilizar componentes y reglas. | Reescritura, TypeScript general y PWA pospuestos. |
| D-02 | 2026-12-11 | Confirmada | Supabase, autenticación individual y grupo privado ampliable a cuatro participantes para aislar perfiles. | Sheets como almacén permanente o plataforma pública. |
| D-03 | 2026-12-11 | Confirmada | Preservar gamificación y Discord interactivo. Centralizar y comprobar equivalencia para evitar divergencias. | Rediseño de puntos, dinámicas nuevas o bot solo informativo excluidos. |
| D-04 | 2026-12-11 | Confirmada | Seis bimestres configurables y acumulado anual derivados de los mismos movimientos. Archivar 2026 para conservar continuidad. | Contadores independientes o borrado por periodo. |
| D-05 | 2026-12-11 | Confirmada | Edición histórica, prevención de hechos futuros y separación entre plan y ejecución para corregir registros sin duplicarlos. | Registro solo por inserción. |
| D-06 | 2026-12-11 | Confirmada | Reutilizar el planificador completo y configurar objetivos por participante para conservar funcionalidad. | Versión reducida desde cero. |
| D-07 | 2026-12-11 | Confirmada | Metas agrupadas y privadas o compartidas sin puntos automáticos para proteger la competición vigente. | Puntuar cualquier objetivo creado. |
| D-08 | 2026-12-11 | Propuesta técnica | Un backend modular, adaptadores temporales, SQLAlchemy y Alembic para migrar gradualmente. | Microservicios o migración en un solo corte sin ensayo. |
| D-09 | 2026-12-11 | Aprobada el 2026-12-14 | Recalcular fechas cerradas sin reasignar premios ni castigos. Avisar de cambios de ganadora según D-54. | Congelar efectos competitivos o aceptar cambios durante un plazo de gracia. |
| D-10 | 2026-12-11 | Propuesta técnica | Inventario individual manual y lista calculada para reproducir el HTML. Conservar composición de consumos históricos. | Descuento automático o inventario común inicial. |
| D-11 | 2026-12-11 | Propuesta técnica | Privacidad por defecto y conservar Cloudinary durante la transición para proteger acceso y referencias. | Trasladar todas las imágenes al inicio. |
| D-12 | 2026-12-11 | Confirmada | Documentación persistente y revisión al final de cada etapa para retomar sesiones con evidencia. | Depender del chat o avanzar automáticamente. |
| D-13 | 2026-12-11 | Adoptada en etapa 1 | Usar unittest y node:test con hojas efímeras y demo temporal para reproducir 1.0 sin instalar dependencias ni conectar servicios. Los defectos observados no se aprueban como reglas. | Instalar pytest y Vitest ahora o iniciar el bot real. |
| D-14 | 2026-12-11 | Adoptada en etapa 2 | Conservar arranque conjunto por defecto y añadir --bot-only para separar procesos sin romper el comando existente. Usar audioop-lts 0.2.2 desde Python 3.13 en entorno virtual. | Cambiar el comando de despliegue o reemplazar la versión del bot. |
| D-15 | 2026-12-11 | Adoptada en etapa 2 | Preservar respuestas de lectura heredadas con cabeceras diagnósticas y omitir caché en fallos. Filtrar latest por participante antes de limitar. | Cambiar códigos de estado o añadir un servicio de caché compartido. |
| D-16 | 2026-12-11 | Adoptada localmente | Lote SQL transaccional versionado en esquema privado para verificar el modelo antes del adaptador. | Posponer Alembic y SQLAlchemy hasta definir la integración. |
| D-17 | 2026-12-11 | Adoptada localmente | Simular Auth en PostgreSQL temporal, aplicar RLS de lectura y reservar escrituras al servidor para proteger cuentas y puntuación. | Conectar directamente a un proyecto externo o permitir escrituras desde el navegador. |
| D-21 | 2026-12-12 | Alcance autorizado | Continuar 3D en desarrollo y pruebas locales independientes de 4–6 y posteriores. No esperar por la falta de conexión remota para ensayar otros módulos. | No declarar cierres ni autorizar migración real. |
| D-22 | 2026-12-12 | Adoptada para pruebas | Separar laboratorio local y 3D por base, código de acceso, cookie, puerto y scripts SQL. Las fechas cerradas solo muestran el recálculo provisional. | Aplicar módulos posteriores a Supabase o fijar D-09 sin aprobación. |
| D-23 | 2026-12-12 | Provisional | Laboratorio con inventario manual, existencias iniciales en cero, rangos de ejemplo, frecuencia por días distintos desde el inicio y RPE diario máximo. | D-10, reglas de cierre y equivalencia de catálogos siguen pendientes para uso real. |
| D-24 | 2026-12-12 | Provisional | Las metas compartidas muestran autoría, nombre, tipo, unidad y objetivo. El historial, los grupos y las notas siguen privados. Los vínculos no conceden puntos. | Compartir las mediciones requeriría otra decisión. |
| D-20 | 2026-12-11 | 3C aprobada. 3D local adoptada, configuración externa pendiente | Adaptador psycopg separado, RLS y rol limitado para la demo. UUID validado por Flask en cada transacción. Conservar 3C como alternativa sin persistencia. | No publicar el esquema privado ni usar una clave de servicio o un usuario administrador en Flask. |
| D-19 | 2026-12-11 | Alcance 3C autorizado, implementación en revisión | Arranque local separado con Auth de desarrollo y almacenes efímeros por UUID. Evita mezclar sesiones con Sheets o datos de producción. | Sustituir el arranque habitual o exponer el esquema privado, descartados. |
| D-18 | 2026-12-11 | Confirmada | fitquest-dev en Free para validar las migraciones, Auth y permisos con datos ficticios. Medir capacidad para tres participantes. | Sin migración de datos reales. Proveedor de imágenes pendiente, ver D-11. |

Al cambiar una decisión, añadir una entrada fechada con motivo, alternativas y referencia a la anterior. Conservar el historial de aprobación.

2026-12-11 · FQ-03-01 · Se mantiene D-18. El nombre fitquest está reservado para producción y queda excluido de las operaciones autorizadas.
2026-12-11 · FQ-03-01. Sin cambios en D-18 tras verificar los prerrequisitos.

2026-12-11 · FQ-03-01. Se mantiene D-16. Generar un único lote desde los originales evita ejecutar SET LOCAL fuera de la transacción. El nombre del proyecto se verifica manualmente.
2026-12-11 · FQ-03-01. Sin cambios en D-18 tras la ejecución informada del lote.
2026-12-11 · FQ-03-01. D-18 vigente. Alta de perfiles ficticios por correspondencia exacta con Auth sin cambiar cuentas ni sobrescribir perfiles existentes.

2026-12-11 · FQ-03-01. D-18 vigente. Se usa una subtransacción reversible para probar permisos sin dejar datos de ensayo. La simulación SQL no acredita un inicio de sesión.

2026-12-11 · D-18 vigente. El ensayo toma el día local de cada perfil como check_day() y conserva la prohibición de registros futuros.

2026-12-11 · D-18 vigente tras la validación informada. Sin cambios de permisos ni de alcance.

2026-12-11 · D-18 vigente. Se mantienen OAuth y permisos de lectura durante el diagnóstico.

2026-12-11 · D-18 vigente. Probar negociación HTTP sin cambiar la protección del equipo ni los permisos.

2026-12-11 · D-18 vigente. Sin cambios de configuración ni permisos. El diagnóstico MCP no condiciona la validación Auth.

2026-12-11 · D-18 vigente. Aplazar MCP por fallo OAuth repetido y continuar con Auth por HTTPS directo desde terminal para evitar guardar secretos o modificar la protección local.

2026-12-11 · D-18 vigente tras el resultado 4/4 comunicado. Esperar revisión antes de integrar el adaptador. MCP sigue pospuesto.

2026-12-12 · D-25 · Adoptada. Consultar el estado del rol antes de configurar. Si ya está activo, verificar sin recrear. Reintentar solo errores de certificado del pooler con certifi y verificación TLS completa. Evitar repetir DDL o deshabilitar TLS.

2026-12-12 · D-25 vigente. Separar la comprobación por conector de la conexión TLS del cliente local.

2026-12-12 · D-25 vigente. Usar la CA descargada en la comprobación TLS sin modificar el modo de verificación.

2026-12-12 · D-26 · Adoptada para 3D. Usar el rol limitado desde una terminal privada y evitar ampliar permisos del conector o guardar claves. Ensayar con dos cuentas ficticias y recrear Flask y la conexión entre comprobaciones.

2026-12-12 · D-27 · Alcance confirmado. Continuar tareas pendientes y ensayar una muestra autorizada. La administradora conserva el corte. Se eligió PostgreSQL temporal en lugar de mezclar historial personal con usuarios ficticios de desarrollo.

2026-12-12 · D-28 · Adoptada para el ensayo. Separar toda clave repetida antes de importar. Elegir la última fila o sumar valores podría alterar la puntuación. Pendiente resolver casos divergentes y D-09 antes del corte.

2026-12-12 · D-29 · Adoptada en desarrollo. Migración incremental con guardas y arranque opcional sobre 3D para ensayar 4–9 con Auth, conservando el acceso anterior. Se descarta reinstalar el esquema o copiar el laboratorio completo.

2026-12-13 · D-30 · Confirmada la vuelta a sliders, valor editable y límite de 5 L de agua. El resto de límites e incrementos se adoptan para ensayo en recordLimits.json. Los pasos del control no redondean al introducir valores manuales. La rueda requiere foco para evitar modificaciones accidentales.

2026-12-13 · D-31 · Adoptada en desarrollo. Incluir fuentes latinas de FitQuest 1.0 con licencias locales para que la interfaz conserve la tipografía con red restringida. Reutilizar SliderInput, pestañas y resumen originales.

2026-12-13 · D-32 · Ensayo de Salud. Mantener el marcado manual y permitir un archivo ficticio por día y cuenta en el equipo local. Evita exponer imágenes o crear un servicio en la nube. Subidas reales y política de conservación pendientes.

2026-12-13 · D-33 · Recordatorios de ensayo. Exigir consentimiento explícito y vínculo activo. Ante entrega incierta, conservar la reserva para revisión en lugar de reintentar automáticamente y arriesgar duplicados.

2026-12-14 · D-34 · Ensayo solicitado. Reutilizar la temporada ficticia 2026 como pretemporada con seis cortes para ver el avance sin mover fechas de 2027. El resumen de día se despliega debajo de la semana para mantener el contexto. La alternativa de panel lateral queda para revisión.

2026-12-14 · D-35 · Requisitos de Registro confirmados. Se conserva el motor de puntuación. Las metas visuales y los hábitos nuevos son personales. Se usa la referencia de 10 000 pasos de Inicio cuando el umbral artificial de ensayo es inferior al mínimo de 50. Al guardar el diario se cuentan tarjetas marcadas, se suman recetas y extras, y se admiten totales manuales sin receta. Se permite guardar otras categorías sin completar nutrición para conservar la edición parcial.

2026-12-14 · D-36 · Decisión técnica de ensayo. Valores adicionales privados por fecha y preferencias por perfil. Análisis de nombre y unidad libres sin calendario obligatorio. Se eligió un segundo directorio de laboratorio local para evitar borrar o alterar el anterior. Solo el entorno ampliado de desarrollo usa la migración incremental. Revisión visual y validación interactiva pendientes.

2026-12-14 · D-37 · FQ-06-03 solicitado. Se reutilizan las tablas de planificación de 2.0 y los estilos de 1.0. Se adoptan intervalos inclusivos sin solapamiento por participante para determinar la fase desde el día. La eliminación lógica conserva fechas, historial y ejecuciones. Las sesiones pendientes quedan sin fase al retirarla, en lugar de borrarlas en cascada. Se admiten días sin fase. Revisión pendiente.

2026-12-14 · D-38 · FQ-09-02. La visibilidad administrativa se limita a identificar las cuentas de ensayo. Se mantiene la identidad autenticada para todas las operaciones. No se permite suplantar cuentas ni leer diarios ajenos. La frase fija de Visión se identifica como ejemplo. No se añade rotación automática. Las ideas de Perfil son propuestas.

2026-12-14 · D-39 · FQ-05-02. Reservar 32 px tras el valor para que el tache no desplace la meta. Al quitar las horas se retira también la calidad vinculada para evitar que quede el valor automático. La calidad, la siesta y el ánimo se pueden quitar individualmente. Los cambios pasan por el borrador habitual.

2026-12-14 · D-40 · FQ-05-02 y FQ-06-02. Actividad muestra una fila por sesión vinculada con controles compactos y marca exterior editable. Composición corporal y Laboratorio se integran en Mediciones. El alta de un hábito queda disponible durante un borrador. Para evitar reinterpretar valores pendientes, la modificación de hábitos existentes se mantiene separada en Configurar hábitos y requiere guardar o descartar el registro primero.

2026-12-14 · D-41 · FQ-07-03. La corrección de un total sustituye solo ese nutriente para la fecha seleccionada hasta restaurar Auto. Se conserva la suma de recetas y extras por separado. Bloquear la edición conserva los ajustes. La corrección se guarda con el diario.

2026-12-14 · D-42 · FQ-09-02. Se amplía D-38 por petición de la usuaria. La administradora puede alternar entre cuentas. En el laboratorio se verifica el rol y cada identidad de destino una vez por sesión vigente para preservar la privacidad. Se descartó adoptar un identificador enviado por el navegador como autorización. Implementado, pendiente de revisión.

2026-12-14 · D-43 · FQ-06-02. La tarjeta abre el alta vinculada o la edición. El alta libre tiene botón propio. Se actualiza la ejecución original con control de versión para conservar el plan y evitar duplicados. La marca exterior es una acción independiente tras guardar. Interacción solicitada e implementación en revisión.

2026-12-14 · D-44 · FQ-07-03. Reservar el espacio del aporte de la receta mantiene estables los selectores. El contador y el resumen toman la meta vigente del diario y usan 5 si falta. Los totales bloqueados se presentan como texto para distinguir la consulta de la edición. Se conserva D-41. Solicitado, en revisión.

2026-12-14 · D-45 · FQ-05-02 y FQ-08-01. Trasladar el alta y configuración de hábitos a Más → Metas sin cambiar las reglas de puntos ni duplicarlos como metas personalizadas. Se conserva la protección de borradores de D-40. La captura de sueño empieza vacía y deja de asignar una calidad al indicar las horas. Se mantiene el borrado conjunto de D-39. Los campos de composición corporal se agrupan sin cambiar el historial. Interfaz solicitada, agrupación y eliminación de la calidad predeterminada en revisión.

2026-12-14 · D-46 · FQ-06-03 y FQ-09-02. Cada sesión pendiente tiene controles propios y un acceso desde la fila semanal. Se reserva espacio al ocultar las acciones para evitar saltos. En equipos sin hover se mantienen visibles. La preferencia de barra lateral se guarda localmente por navegador y se conserva la navegación móvil. Solicitado, entrega en revisión.

2026-12-14 · D-47 · FQ-04-02 y FQ-09-02. Añadir ejemplos visuales en la entrada ampliada para revisar Logros y Timeline sin sembrar puntuación ni alterar el calendario competitivo. Perfil y Metas siguen en discusión. La exploración de la hoja se limitó a estructura y conteos, sin leer el diario. Ver [ROADMAP](ROADMAP.md).

2026-12-14 · D-48 · FQ-05-02 y FQ-08-01/02. Confirmado por la usuaria. Cada participante reparte hasta 100 puntos al día sin aprobación administrativa. Se admite cero y se avisa si sobra margen. Seguimiento personal y Salud sin puntos. Sustituye la exclusión general de presupuestos. La referencia 30/40/20/10 de la interfaz no se adopta como tope por carril al no haber una regla de bloqueo confirmada. Vigencia desde el día del cambio para conservar los resultados anteriores. Revisión de la implementación pendiente.

2026-12-14 · D-49 · FQ-06-03 y FQ-09-01/02. La usuaria aprueba la estructura de Perfil y recuperar la presentación de Metas de 1.0. Sustituye D-46 en la edición desde la semana. Se elige la fecha en la semana y se edita cada sesión en el día para evitar confundir las dos vistas. Ocultar la barra desde su división. Rango inicial de 30 días y reporte local de texto seleccionable como decisiones de interfaz en revisión.

2026-12-14 · D-50 · FQ-03-05. Retirar identificadores de las URL del laboratorio y la consulta a /user en la sesión web. Se mantiene el máximo de una hora con aviso cinco minutos antes. La comprobación se realiza mediante rotación en servidor, sin ampliar el plazo ni confiar en la identidad enviada por el cliente. Un fallo temporal de conexión conserva la vista hasta el vencimiento. La caducidad descarta borradores para evitar su exposición a otra cuenta. Adoptada para ensayo, pendiente comprobación en 8083.

2026-12-14 · D-51 · FQ-07-03 y FQ-10-01/02. Usar una semana con filas de horarios en escritorio y una fecha activa en móvil para evitar desplazamiento lateral. Cambiar una comida desde un selector común. Discord se comprueba por consulta autenticada de solo lectura y dobles. Arrancar el cliente anterior activaría tareas sobre Sheets y canales reales. Prueba de entrega real fuera de esta revisión.

2026-12-14 · D-52 · FQ-03-02. Confirmada por la usuaria para el ensayo local. Se amplía la muestra al historial de T-06 con Sheets de solo lectura. Si hay dos capturas de la misma cuenta, fecha y hábito prevalece la última fila física con sus propios puntos, incluso si cambia la clasificación. Datos no proporciona una hora fiable por captura. Las filas anteriores quedan como revisiones sin sumar. Se descarta mantener el doble cómputo de 1.0. Sustituye D-28 para estos pares. Apartar la medición inválida sin sustituirla. No resuelve D-09 sobre resultados oficiales ni autoriza el corte.

2026-12-14 · D-53 · FQ-03-05 y FQ-09-01/02. La usuaria acepta por ahora la interfaz y confirma guardar preferencias, salir y volver a entrar en desarrollo. Validación de D-50 en el recorrido interactivo, con caducidad comprobada por reloj simulado. El pulido visual final queda pospuesto.

2026-12-14 · D-54 · Aprobada D-09 y aplicación del historial solo en fitquest-dev. Registrar el cambio neto por intervalo y transacción en la base para que sobreviva a reinicios y sea visible solo para participantes. Se descartan avisos efímeros y cambios intermedios. El proceso de cierre archiva temporadas solo cuando ya terminaron.

2026-12-14 · D-55 · Confirmada. Usar Puntos extra una vez cuando se obtiene un logro nuevo. Restaurar primero los desbloqueos antiguos sin bonos retroactivos. Se descarta tanto ignorar la columna como repuntuar el pasado. Conservar las reglas evaluables de 1.0 sin deducir condiciones del texto libre.

2026-12-14 · D-56 · Confirmada. Bingo de 16 casillas, una línea de cuatro en cualquier dirección válida, un bono por participante y tablero. El envío de imagen por chat sigue siendo opcional. Se descarta usar solo una clave cuando hay tablero. Selección provisional en la vista, cumplimiento confirmado persistente. Autorizados tablero y logro ficticios en desarrollo, sin subir catálogos reales.

2026-12-15 · D-57 · FQ-05-01/02. Decisión técnica adoptada para el ensayo. Flask y el adaptador vinculado comparten lectura, guardado y desbloqueo mediante diary_details.journal. Llamar directamente a patch_day en Discord omitía la coordinación de datos derivados de comidas. La fecha se valida con el reloj del perfil y el reintento con versión antigua se rechaza. La comprobación de transporte real depende de FQ-10-01 y de D-51.

2026-12-15 · D-58 · FQ-05-02. Recuperación manual del borrador ante cambios simultáneos. Se permite conservar valores independientes si el servidor mantiene su valor original. No fusionar automáticamente datos relacionados ni sobrescribir un campo modificado por otra sesión. Conservar la copia original en memoria evita persistir mediciones en el navegador.

2026-12-15 · D-59 · FQ-06 a FQ-10. La usuaria autoriza avanzar conjuntamente hasta la etapa 10 y subir commits breves en español. Rama fitquest/etapas-6-10 separada de main. Entregas en revisión. Se mantiene la reserva de producción y de altas en servicios externos. Se documenta el corte en lugar de ejecutarlo.

2026-12-15 · D-60 · FQ-06 y FQ-07. Adoptada para desarrollo. Comparar la versión de la fase o la sesión al editar para evitar sobreescritura entre pestañas. Guardar horarios personales en las preferencias existentes, conservando horario base y referencias del catálogo. Se descarta modificar horarios globalmente o exigir una nueva migración para Plan.

2026-12-15 · D-61 · FQ-08 y FQ-09. Adoptada para desarrollo. Reutilizar el identificador del intento al repetir la misma medición. Sumar aportaciones iguales intencionales sigue siendo válido. Permitir vínculos nuevos solo con instancias vigentes de la participante. Rechazar fotos futuras o fuera del directorio y diferenciar fallo de lectura de galería vacía. La solución de almacenamiento definitivo requiere FQ-11.

2026-12-15 · D-62 · FQ-10. Adoptada para ensayo. Separar el proceso de Discord 2.0 de bot.py para impedir que ejecute tareas de Sheets. Sustituir la vinculación en memoria por códigos de un uso guardados como huellas en PostgreSQL. Consentimiento explícito, revocable y separado de la vinculación. Mantener los mensajes personales en privado y las publicaciones de competición en el canal del grupo. Los roles de ensayo, el servidor de Discord, los permisos y esta distribución de mensajes requieren validación externa antes de la activación. Ante resultado incierto se conserva la reserva y se evita el reenvío automático.

2026-12-15 · D-63 · FQ-09-02. El conector confirmó que el ensayo de 75 Hard se basa en los ejemplos del cliente. Cuando exista acceso por cuenta, la configuración de PostgreSQL tiene prioridad, incluso si desactiva el reto. Conservar la configuración de demo si no hay fila o falta el permiso permite seguir en 8083 sin modificar el servicio. No insertar intentos ni activar perfiles en remoto.

2026-12-17 · D-64 · FQ-11. Autorizado iniciar 11A y 11B. Se adopta la secuencia A–E de la tabla de producción, pues la usuaria reserva C para Supabase. El antiguo rótulo de corte 11B era ambiguo. D y E requieren aprobación separada.

2026-12-17 · D-65 · FQ-11-01. Decisión técnica en revisión. Compartir módulos de 2.0 y aislar la compilación, roles e identidades para proteger los perfiles de 1.0. Conservar advertencias en desarrollo. Un proceso con sesiones volátiles, renovación serializada por cookie, conexiones por solicitud y fotos en volumen privado evita introducir otro servicio. Reiniciar exige volver a entrar. El alojamiento final queda pendiente.

2026-12-17 · D-66 · FQ-11-01. Ensayo provisional. Mantener reglas de Metas con vigencia 2026, calendario de Plan de 1.0 y tipo original en detalles con actividad libre. Conservar referencias como huellas y apartar fechas, personas y tableros ambiguos para evitar atribuciones o bonos inventados. Estas conversiones requieren revisión antes del corte. No se aprobaron exclusiones definitivas.

2026-12-17 · D-67 · FQ-11-01. Aprobadas las recomendaciones de conciliación. Para el ensayo, recuperar los dos rangos de Plan convertidos a fechas según el número de fase y las semanas contiguas. Conservar la categoría original, extender las reglas vigentes a 2027 y probar ajustes y penalizaciones. Sustituye la conversión provisional de D-66. No inventar horarios, disciplinas específicas ni tableros. Dejar vencer las publicaciones activas en 1.0 antes del corte.

2026-12-17 · D-68 · FQ-11-01. Decisión técnica en revisión. Conservar los resúmenes originales de rachas para auditoría, recalcular desde el detalle según D-52 y mantener separadas la continuidad por capturas de Sheets y la continuidad diaria de logros. No hay evidencia para atribuir dos hitos a una cuenta histórica. Se aíslan con huella de titular y sin perfil, pendientes de resolución. Publicarlos como generales expondría datos privados. La ausencia de UUID reales limita la aprobación de 11B hasta el enlace de Auth.

2026-12-17 · D-69 · FQ-11-02. La usuaria autoriza adelantar 11D y 11E en local sin empezar 11C. Usar otra base vacía y verificar rollback, aplicación y repetición. Conservar varias fotos de una misma fecha e imágenes de Visión en volumen privado. La copia de ensayo se descarta. Sin autorización para configurar infraestructura, ejecutar el corte real o publicar servicios.

2026-12-21 · Sin decisión nueva. La consulta sobre prepare_release.py mantiene D-69 y la autorización de 11C pendiente.

2026-12-21 · FQ-11-01 · Sin decisión nueva. Se registra la revisión visual favorable de 11A sin ampliar el alcance de D-69.

2026-12-21 · D-70 · FQ-11-01. La usuaria decide descartar los dos hitos sin titular de D-68 en la migración. No reasignarlos ni publicarlos. Conservar el origen intacto y verificar la exclusión antes del corte.

2026-12-21 · D-71 · FQ-11-01. La usuaria confirma que fitquest existe y desea mantener Supabase Free. Planificar copias externas y recuperación sin contratar servicios. Se mantiene D-69.

2026-12-21 · FQ-11-01 · Sin nueva decisión de alojamiento. La usuaria informa de monitorización externa en 1.0. Cloudinary como origen coincide con D-11. Sigue vigente el destino privado de D-69.

2026-12-21 · FQ-11-01 · Sin nueva decisión. La comprobación inicial comunicada por la usuaria mantiene D-69 y D-71.

2026-12-21 · D-72 · FQ-11-01. Autorizada 11C con Supabase Free y continuidad prevista de Render y UptimeRobot. Informar de ajustes de ambos al finalizar la migración. D-69 sigue vigente para almacenamiento privado, corte, despliegue y Discord. Cambiar el modelo de almacenamiento requiere decisión.

2026-12-21 · FQ-11-01 · Sin decisión nueva de proveedor o compresión. Se evalúa un presupuesto de espacio para imágenes en Free.

2026-12-21 · D-73 · FQ-11-01. La usuaria fija el aviso de capacidad al alcanzar o superar el 90 % del almacenamiento de archivos. Las 5.000 a 10.000 fotos son una estimación orientativa, sin cuota por cantidad.

2026-12-22 · D-74 · FQ-11-01. Autorizada la implementación de Storage privado, compresión, aviso D-73 y respaldo en 11C. El bucket privado sustituye al volumen persistente de D-69 para Render. El servidor usa la sesión activa y la clave publicable. Se conserva el origen histórico intacto. El umbral se presenta a administración y mide los bytes del proyecto frente al presupuesto configurado. Pendiente verificación remota.

2026-12-22 · FQ-11-01 · Sin decisiones nuevas. Aclarado el uso de Session pooler para la copia de aplicación de D-74.

2026-12-22 · FQ-11-01. Se mantiene D-74. El ensayo conserva los permisos exportados mediante roles locales sin acceso en el clúster descartable.

2026-12-22 · FQ-11-01 · Sin cambio de autorización. PRODUCTION enumera las invitaciones antes del lote en preparación y después en la ventana de corte. El lote 001–005 instala el esquema sin cuentas previas. Se mantiene la validación de identidades antes de cargar perfiles y datos.

2026-12-22 · FQ-11-01. Sin nueva autorización de Git ni despliegue. El inventario T-19 descarta repetir 001–005. Se mantiene el esquema privado fuera del acceso público.

2026-12-22 · D-75 · FQ-11-01. La usuaria autoriza commits y push a fitquest/etapas-11a-11b. Se mantiene main intacta, sin merge, despliegue ni activación de servicios.

2026-12-22 · D-76 · FQ-11-01. Autorizada la instalación de 007 y 006. Aceptar 200000 bytes o los 204800 del panel en la comprobación del bucket privado. Sin cambios en la compresión. Diferir 006 hasta disponer de perfiles, comprobar fechas y evitar duplicar el calendario del corte.

2026-12-22 · FQ-11-01 · Sin cambio de autorización. Se propone mantener la URL de Render y valorar invitaciones individuales generadas desde un entorno privado. Pendiente decidir el canal.

2026-12-22 · D-77 · FQ-11-01. Aceptada la generación local de enlaces individuales de invitación y recuperación con entrega privada manual sin SMTP. Se recomienda una cuenta por participante y asignar admin a la cuenta habitual de la administradora. Sin altas, asignación efectiva ni envíos en esta sesión.

2026-12-22 · FQ-11-01 · Se mantiene D-77. El vínculo histórico se valida con la cuenta completa y el UUID. No registrar identificadores ni enlaces en Git.

2026-12-22 · D-78 · FQ-11-01. Separar la creación de cuentas no confirmadas del envío manual de invitaciones D-77 para disponer de UUID antes del despliegue.

2026-12-22 · D-79 · FQ-11-01. La usuaria autoriza mantener una tercera cuenta únicamente en Sheets. Seleccionar las dos cuentas confirmadas por correspondencia explícita, sin inferir el rol por orden ni reasignar datos. Para D-76 aplicar los inicios de temporada de 006, incluidos los del archivo, y las cinco franjas iniciales editables. No repetir el calendario en el corte.

## D-80 · 2026-12-22 · Transición de 1.0 a 2.0

La administradora autoriza mantener 1.0 operativa y suspender únicamente nuevas publicaciones de retos y bingos. Autoriza 11D una vez cerradas las publicaciones, congelado el origen y verificada la recuperación. Autoriza 11E solo para la web después de conciliación y validación privada. Revisar Render y UptimeRobot. Quedan fuera Discord 2.0 y envíos reales.

## D-81 · 2026-12-22 · Retirada de publicaciones abiertas

Autorizada la eliminación de las publicaciones pendientes sin esperar al vencimiento. Se retiraron seis, incluido un mini-reto adicional, solo de RetosHistóricos. Se mantiene D-80 para el corte y la activación. No se publicaron reemplazos.

## D-82 · 2026-12-22 · Arranque web

Se propone Waitress en una sola instancia detrás del HTTPS del servicio Python de Render, sin proceso Discord. Mantener las condiciones de D-80. La configuración real del servicio sigue pendiente de comprobar.

## D-83 · 2026-12-22 · Restauración local de copias del proveedor

En el clúster temporal se omiten solo sentencias independientes de metadatos pg_attver de columnas de fitquest que PostgreSQL local rechaza. Mantener intactos archivo, datos, permisos y restricciones. Ante otros errores detener y revisar. Sin cambios en la autorización de corte.

## D-84 · 2026-12-22 · Lecturas del corte

Agrupar valores y fórmulas por separado. Reintentar únicamente lecturas transitorias de Google. Mantener las tres comparaciones del origen y evitar reintentos automáticos de escrituras. Diagnosticar PostgreSQL por etapa, ubicación y SQLSTATE disponible, sin valores ni consultas.

## D-85 · 2026-12-22 · Inicio de 11E

Tras la confirmación del corte por la administradora se mantiene congelado el origen. El asistente de activación usa credenciales introducidas localmente y habilita solo fq_app. Mantener Discord apagado y publicar la web tras la validación privada conforme a D-80.

## D-86 · 2026-12-22 · Web y Discord en producción

La administradora solicita expresamente activar el bot, recordatorios y publicaciones. Actualiza el alcance web de D-80 y D-85. Un servicio Render, rol independiente y una sola instancia de tareas. Al reconectar recuperar publicaciones pendientes del día sin repetir reservas. Mantener consentimiento individual para avisos privados.

2026-12-22 · D-86 vigente sin cambios. Continuar la publicación conjunta desde el paso 5.

2026-12-22 · D-86 sigue vigente. Diagnosticar la configuración sin imprimir nombres desconocidos ni valores.

## D-87 · 2026-12-22 · Preferencias y reinicio

La titular eligió el plan de entrenamiento por perfil y reiniciar los logros de ambas cuentas conservando los puntos. Los hitos se asocian por fecha dentro del plan. Se conserva el límite absoluto de una hora al renovar credenciales. Los hábitos binarios distinguen sí, no y sin registro. Los cambios de calendario de Discord respetan las ejecuciones ya procesadas.
