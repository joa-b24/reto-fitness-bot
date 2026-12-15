# FitQuest 2.0 | Especificación funcional 1.0

Los requisitos siguientes están confirmados. Las propuestas técnicas y la cuestión abierta figuran en [DECISIONS](DECISIONS.md). La ejecución se controla en [PROGRESS](PROGRESS.md).

## Producto y participantes

Aplicación privada para un grupo pequeño que pasa de dos a cuatro participantes. Cuentas individuales y altas controladas. Conservar identidad visual, uso móvil y escritorio, historial y motivación compartida. La administradora gestiona contenidos de retos, premios y castigos. Las participantes controlan la privacidad de sus metas.

## Navegación y flujos

| Sección | Comportamiento requerido |
|---|---|
| Inicio | Resumen diario y semanal, clasificación visible, racha, retos, próximos entrenamientos, comidas, alertas, timeline y acceso a 75 Hard. |
| Registro | Seleccionar fecha, cargar valores vigentes, crear, corregir, desmarcar y guardar parcialmente. Proteger borradores al cambiar de cuenta o día. Admitir días anteriores y bloquear hechos futuros en web, API y Discord. |
| Visión | Conservar tablero, imágenes, textos y objetivos. |
| Plan | Entrenamiento por fases y sesiones, planificación nutricional semanal. Permitir planificar fechas futuras. |
| Perfil | Sustituir Insights conservando gráficas, reportes y mapas de calor. Mostrar datos actuales, evolución e historial por fechas y temporadas. |
| Más | Retos activos, 75 Hard en pestaña separada, ranking, logros, premios y castigos, Metas, fotos, timeline, temporadas y configuración. Mantener bingo. |

Registro incluye Actividad (antes Deporte), Nutrición, Salud (peso, cintura y fotos), Hábitos y Descanso. Diferenciar ausencia, cero y respuesta negativa. Mostrar comidas como tarjetas en cuadrícula. Conservar integraciones de 75 Hard con Inicio y Registro.

Actividad admite iconos por actividad, varias sesiones diarias y duración, esfuerzo percibido, exterior, distancia y notas según corresponda. Permitir completar, sustituir, omitir o reprogramar conservando el plan original, y registrar sesiones libres o adicionales.

## Competición

Conservar reglas de puntos, antimetas, penalizaciones por unidad, ajustes, bonificaciones, retos diarios y semanales, clasificaciones, bingo, logros, rachas, premios, castigos y 75 Hard. Mantener interacción y automatizaciones de Discord. Corregir duplicidades e inconsistencias con pruebas de equivalencia. Consultar discrepancias que exijan elegir una regla. Conservar cierre semanal y sumar clasificaciones bimestrales y anual sin introducir premios nuevos.

Archivar 2026 con checkpoints e historial. Fechas de temporada y periodos configurables. Para 2027 usar del 1 de enero al 31 de diciembre con seis bimestres completos de calendario.

| Bimestre | Desde | Hasta inclusive |
|---|---|---|
| 1 | 01 ene | 28 feb |
| 2 | 01 mar | 30 abr |
| 3 | 01 may | 30 jun |
| 4 | 01 jul | 31 ago |
| 5 | 01 sep | 31 oct |
| 6 | 01 nov | 31 dic |

Una única fuente de puntuación por fecha efectiva. La suma bimestral debe coincidir con la anual para el mismo corte. Cambiar de bimestre conserva registros, metas, mediciones, intentos, rachas, planes e historial. Corregir una fecha cerrada recalcula los resultados afectados y deja aviso a las participantes si cambia la ganadora de la semana, bimestre o temporada. Se respetan premios y castigos ya asignados.

Bingo 4×4 en Más → Retos activos. Marcar cuatro casillas en una fila, columna o diagonal y confirmar. Todas las líneas otorgan el mismo bono una sola vez por participante y tablero. La imagen compartida en Discord es opcional. Cada logro nuevo concede una vez los puntos extra configurados. Los desbloqueos previos conservan el historial sin añadir puntos.

## Nutrición

Integrar el HTML existente en Plan → Nutrición. Conservar vistas semanal y diaria, selección y sustitución por horario, menú por categorías, alta y edición de recetas, ingredientes, cantidades, unidades, inventario editable, totales y barras de macronutrientes, advertencias y compras agrupadas con necesario, disponible y faltante. Persistir semanas con fechas, horarios y objetivos individuales. Vincular comidas previstas con las consumidas, admitiendo sustituciones y comidas libres. Detalle de reutilización en [ARCHITECTURE](ARCHITECTURE.md).

## Metas personales

Ampliar Más → Metas junto a las metas puntuables existentes. Permitir crear, agrupar, editar, consultar y archivar objetivos ascendentes, descendentes, acumulativos, por etapas y por frecuencia. Admitir unidades personalizadas, valores inicial, actual y objetivo según tipo, historial, fecha límite opcional y privacidad. Permitir compartir o vincular expresamente a retos compatibles. No generar puntos automáticos.

## Discord

Conservar comandos interactivos, registro, consultas, eventos y mensajes existentes. Añadir recordatorios individuales de comidas y sesiones según horario y estado. Evitar avisos repetidos, completados o cancelados. Mantener la competición compartida y proteger datos privados.

## Exclusiones

Se excluyen tiendas, monedas y modalidades competitivas nuevas. El único cambio al reparto de puntos es el límite diario confirmado en D-48. Sin renovación editorial de catálogos, plataforma pública, comunidades avanzadas, planificación profesional, social o integral, reescritura general ni aplicación nativa. TypeScript general y PWA quedan pospuestos hasta una versión estable.

### Registro · 2026-12-13

La usuaria confirma los controles de FitQuest 1.0, tipografías y estilos consistentes, sliders con valor editable y pasos por métrica. Agua admite hasta 5 litros en Registro. El reto 75 Hard debe poder revisarse con historial ficticio. Los demás límites de la demo y las decisiones provisionales de Salud se registran en D-30 a D-32.

### Inicio y Registro · 2026-12-14

- Inicio conserva la cronología con semanas, fechas, avance y checkpoints. El subtítulo permite elegir la clasificación. Pendientes reúne las comidas y sesiones programadas sin completar de hoy y los seis días siguientes. La semana abre un resumen con acceso a editar fechas permitidas.
- Registro mantiene las pestañas y el contenido visible durante cambios de fecha. Guardar se habilita con cambios válidos. Descartar y quitar dato usan iconos. El resumen se agrupa por categoría.
- Actividad abre con Movimiento y admite desde 50 pasos enteros. La tarjeta de una sesión programada abre el formulario para completarla o sustituirla. Se puede omitir y recuperar. El estado se muestra en una etiqueta sin numeración. «+ Sesión libre» abre un alta independiente. Al seleccionar una ejecución guardada, libre o vinculada, se precargan sus datos y solo se habilita guardar si cambian. «Al aire libre» aparece únicamente dentro de las tarjetas de ejecuciones guardadas.
- Nutrición agrupa alimentación limpia y la marca sin azúcar. Tarjetas en tres columnas adaptables, selección de receta, marcado amarillo sin receta y espacio reservado para el aporte de la receta. Contador y resumen usan la meta vigente de comidas, con 5 por defecto. Los totales proceden de las comidas y extras. Con el candado verde cerrado se muestran como texto. El candado abierto en ámbar permite corregir y restaurar cada nutriente.
- Salud muestra las mediciones anteriores como referencia, sin cargarlas como entradas. Peso y cintura requieren valores positivos y muestran la diferencia. Composición corporal y Laboratorio se despliegan dentro de Mediciones y tienen historial privado. Composición corporal agrupa porcentajes con deslizadores, masa y distribución, y otros indicadores. La marca de foto puede ser manual o derivarse del archivo.
- Cada participante puede agrupar y configurar hábitos con meta, unidad, dirección, icono y control numérico, deslizador, botones o selección múltiple. El alta y la configuración están en Más → Metas. En Registro las tarjetas violetas se agrupan por categoría y reparten el ancho disponible entre hasta tres tarjetas por fila. Los círculos distinguen ausencia de registro, registro y cumplimiento. En Descanso las horas de sueño se capturan directamente, sin botón previo ni valores automáticos de horas o calidad.

### Plan, navegación y Metas · 2026-12-14

En Plan se recuperan el selector Entrenamiento/Nutrición y la presentación por fases de 1.0. Se pueden crear, editar y eliminar fases. El progreso indica tiempo transcurrido. La semana navegable y el detalle del día se presentan en columnas y se apilan en pantallas estrechas. Cada fecha admite varias sesiones con título, actividad, duración, hora, etiquetas y descripción. Se pueden añadir, editar, quitar o reprogramar sesiones previstas. La semana permite elegir día. Solo el detalle diario permite editar cada planificación, incluso con varias sesiones y después de ejecutarlas. La ejecución real se corrige en Registro. Eliminar y las acciones de fase se revelan al pasar el cursor o recibir foco, y permanecen accesibles en dispositivos táctiles. Reprogramar se distingue de las etiquetas. El alta admite hora opcional en formato de 24 horas.

La clasificación mantiene el selector en el subtítulo. Los avisos temporales se distinguen en gris con ** al inicio. La barra identifica la cuenta activa. La administradora puede cambiar entre cuentas desde la cabecera y la barra lateral. El laboratorio verifica cada cuenta al abrirla por primera vez en la sesión ([D-42](DECISIONS.md)). El formulario de Metas explicita la privacidad y adapta los campos a cada tipo de objetivo. La barra lateral de escritorio se puede ocultar y recuperar desde su división con el contenido. El laboratorio incluye ejemplos de logros y de Timeline en Más con la presentación de 1.0.

### Metas, Perfil y Nutrición · Revisión del 14 de diciembre

- Cada participante gestiona sus metas diarias sin aprobación administrativa. La suma de puntos configurados admite de 0 a 100. Un total menor muestra un aviso y permite guardar. El límite excluye retos y bonificaciones. La distribución por carril se muestra como referencia. Las metas personales y las mediciones de Salud quedan fuera del reparto.
- Más → Metas recupera las filas de progreso de 1.0. Permite filtrar por tipo y archivo, crear y editar, registrar avances, retirar conservando historial y abrir Perfil en el periodo o fase elegidos.
- Perfil reúne Resumen, Estadísticas, Salud, Puntos y Configuración. Admite indicadores y metas destacadas, comparación de periodos y series, registro desde una gráfica diaria, evolución por fase, laboratorio por unidad, comparador de fotos y reporte local seleccionable. El alias se aplica al Perfil. El ocultamiento visual de Salud complementa el aislamiento entre cuentas.
- Plan → Nutrición muestra la semana de lunes a domingo y los horarios de cada comida. En espacios estrechos se elige una fecha en la franja semanal y se abre el detalle con sus macros. Menú, Inventario, Compras y Objetivos siguen disponibles.

### Historial anterior · ensayo autorizado de la etapa 3

Para cada cuenta, fecha y hábito se conserva la última captura en el orden del origen, incluidos sus puntos. Las anteriores permanecen en el historial de revisiones y quedan fuera del cómputo. Las mediciones inválidas se apartan. Se conservan los agregados sin inventar sesiones. El ensayo de [D-52](DECISIONS.md) no modifica los resultados publicados de 1.0.
