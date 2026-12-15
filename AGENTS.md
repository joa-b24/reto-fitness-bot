# FitQuest 2.0 | Guía de trabajo

Aplica a todo el repositorio. Trabaja en español. Usa los documentos versionados para retomar el proyecto sin depender del chat.

## Inicio de sesión

1. Lee [PROGRESS](docs/PROGRESS.md) y comprueba la última autorización explícita, la etapa y las tareas abiertas. Revisa el estado de Git y respeta los cambios ajenos.
2. Busca el identificador en [ROADMAP](docs/ROADMAP.md). Consulta [SPECIFICATION](docs/SPECIFICATION.md) y [DECISIONS](docs/DECISIONS.md) antes de interpretar requisitos. Para código o migraciones revisa [ARCHITECTURE](docs/ARCHITECTURE.md) y los casos de [TESTING](docs/TESTING.md).
3. Verifica la implementación real. El [README](README.md) documenta la versión anterior, sus hojas y operación. El README del frontend es una plantilla. La lista local tasks.md es histórica y no está versionada. Ante contradicciones registra el hallazgo y consulta antes de alterar requisitos aprobados.

## Límites y convenciones

- Trabaja solo en la etapa autorizada. Planificar una tarea o aprobar su alcance no autoriza ejecutarla. Respeta las restricciones vigentes sobre código, dependencias, datos, servicios, commits, pushes y despliegues.
- Conserva gamificación, contratos y comportamiento existentes. Antes de refactorizar cubre las reglas con pruebas de referencia. Reutiliza React/JSX, CSS Modules y Python. Centraliza reglas de web y Discord. Evita reescrituras y cambios incidentales.
- Usa datos sintéticos y dobles locales. Aísla configuración, Google Sheets, Discord, imágenes, reloj y tareas antes de importar módulos con efectos externos.
- No guardes en documentación, ejemplos, capturas, trazas ni evidencias versionadas credenciales, secretos, tokens, identificadores reales, información personal o médica. No copies archivos de entorno, perfiles ni logs.
- Asigna identificadores estables FQ-EE-NN a tareas, D-NN a decisiones y T-NN a pruebas. No reutilices identificadores. Enlaza al documento responsable en vez de repetir el contenido.

## Cierre de sesión

1. Actualiza PROGRESS con fecha, alcance autorizado, tareas, estado de entrega, validación, aprobación, bloqueos, deuda y siguiente acción. Registra toda desviación y su motivo.
2. Actualiza DECISIONS y TESTING con las decisiones y verificaciones de la sesión, incluso si no hubo novedades o no se ejecutaron pruebas. Conserva el historial. Registra cambios relevantes por versión en [CHANGELOG](docs/CHANGELOG.md).
3. Solo cierra una tarea tras satisfacer sus criterios de aceptación y vincular evidencia. Distingue implementación, prueba y aprobación. Una prueba omitida no equivale a una prueba superada.
4. Revisa el cambio final. Al terminar cada etapa, detente, resume resultados, riesgos y pendientes y espera aprobación explícita para la siguiente.
