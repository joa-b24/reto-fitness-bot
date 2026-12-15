# FitQuest 1.0 · Referencia de etapa 1

FQ-01-01 · 2026-12-11. Rama local fitquest/etapa-1 creada desde main en c94f598b1a065ad59644a6589f320e2e9d5bb7bb. Sin diferencias rastreadas al inicio. AGENTS.md y los siete documentos de planificación ya estaban sin seguimiento. El identificador recupera el código rastreado, no los documentos locales, datos de Sheets ni archivos ignorados. Para comparar un archivo usar `git diff c94f598b1a065ad59644a6589f320e2e9d5bb7bb -- habitos.py`. Para recuperar la referencia usar una copia de trabajo separada de ese commit, conservando los archivos locales.

## Entorno observado

Windows, Python 3.14.3, Flask 3.1.3, pytz 2026.2, discord.py 2.4.0, gspread 6.1.2, oauth2client 4.1.3 y python-dotenv 1.2.2. Node 24.13.1, Vite 8.0.14, React y React DOM 19.2.6, SWR 2.4.1, Recharts 3.8.1 y Lucide React 1.16.0. El import de discord falla por ausencia de audioop. Las pruebas invocan funciones usadas por el bot, sin cargar bot.py ni sus clientes.

## Contratos en el código actual

Complementa las secciones 2 y 5–7 del [README](../README.md). No asumir que las fórmulas reales de Sheets se han verificado.

- Flask recibe POST /api/registro con user, fecha y entries de habito y valor. Devuelve message y results con habito, valor, cumplido y puntos. Campos obligatorios ausentes dan 400, participante sin metas da 404. El POST inserta filas y dispara revisión de logros. POST /api/check-logros, /api/fotos y /api/vision son escrituras adicionales.
- Lecturas GET bajo /api para users, latest, ranking, points, habits, retos, heatmap, kpi, checkpoints, vision, plan, metas, logros, logros-usuario, fotos, historia y hard75. Ranking toma type y top y devuelve usuario y puntos. Latest limita por orden de inserción e ignora user. Las claves de caché de ambos omiten parámetros. clear-cache y retos-debug son auxiliares.
- Discord reconoce líneas de hábito y medición con valor, !ranking, !total_ranking, !finsemana, !reto_semanal, !mini_reto, !bingo, !sugerencias, !subirmeta, !stats, !resumen, !logros y !help. Reclamos por «reto semanal completado, ID», «mini-reto completado, ID» y «bingo CLAVE».
- tasks.py comprueba cada minuto. Mini diario 05:00, revisión de faltantes sin rellenar 07:00, aviso 23:00, estadística 23:30, revisión de retos 23:45. Lunes 05:00 retos y 06:00 cierre, miércoles 05:00 bingo, domingo 23:00 logros y 23:59 resumen. Revisar el código ante comentarios antiguos del bot.

## Comportamiento observado y discrepancias

- habitos.py y keep_alive.py cumplen en igualdad. Meta ascendente usa ≥ y descendente ≤. Antimeta estricta. Penalización por unidades completas de déficit o exceso, con penalización base al romper antimeta sin unidades completas. Ajuste por racha aumenta 10 % y concede 10 puntos. Las mediciones de Discord se guardan sin puntos.
- Repetir el POST suma otra fila. Dos envíos de 8 producen 16. validar_reto comprueba vencimiento para mini y semanal, pero acepta dos veces un bingo vencido y añade 20 cada vez. Las pruebas de comportamiento heredado deben cambiar junto a la corrección autorizada, sin perpetuar el defecto.
- Un mini dura un día y se seleccionan hasta tres retos semanales por siete días. RS01 cuenta fechas distintas. El cierre toma primera y última fila incluso en empate. La ordenación depende de Sheets.
- El bot reconoce logros de puntos, retos y hábitos y escribe una fila con bono en Datos. La web utiliza otro catálogo de criterios y registra desbloqueos en LogrosUsuario. No se ha determinado la equivalencia de ambos catálogos reales.
- La racha máxima de Flask cuenta fechas consecutivas distintas. En 75 Hard se combinan máximos, se admite tolerancia hasta la hora configurada, una corrección puede restaurar la racha y el día 75 consolida el resultado. La condición de sesiones comprueba cantidad y exterior sin validar minutos individuales.

[Pruebas y demo](TESTING.md). Cobertura representativa de las reglas, sin validar fórmulas remotas, imágenes, renderizado del bingo, entregas de Discord ni interfaz en navegador.
