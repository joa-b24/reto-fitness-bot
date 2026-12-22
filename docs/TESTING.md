# Estrategia y evidencias

Caracterizar 1.0 antes de extraer reglas. Combinar pruebas unitarias, integración de contratos y recorridos de interfaz. Usar reloj controlado, datos sintéticos, dobles de Sheets, Discord e imágenes y entorno de ensayo aislado. No publicar mensajes reales ni conectar con producción sin autorización. Una discrepancia ambigua se documenta antes de decidir el resultado esperado.

## Casos de referencia

| ID | Comprobación y resultado esperado |
|---|---|
| T-00 | Verificar ocho archivos permitidos, enlaces, referencias y ausencia de otros cambios en Git. |
| T-01 | Comparar metas ascendentes y descendentes, igualdad, antimetas, penalización por unidad, bonos, cero, ausencia y medición sin puntos con la referencia de 1.0. |
| T-02 | Comparar retos diarios y semanales, bingo, empates, cierre, premios, castigos y logros. Reintentos sin dobles asignaciones. |
| T-03 | Comparar rachas, tolerancia, intentos, reinicios, edición histórica y final de 75 Hard con comportamiento observado. |
| T-04 | Mismo dato desde web y Discord produce mismo estado. Probar reconexión, arranque independiente, caché por parámetros y fallos de lectura. |
| T-05 | Cuatro perfiles sintéticos, sesión inválida, cambio de cuenta y acceso cruzado a privados denegado, incluidos archivos. |
| T-06 | Importar dos veces, comparar registros, puntos, logros, fotos y referencias. Mantener agregados incompletos y registrar diferencias. |
| T-07 | Probar cambios de año, seis bimestres, semanas partidas, negativos y correcciones según D-09. Suma anual idéntica al total de periodos. |
| T-08 | Guardar parcialmente, repetir, desmarcar, corregir a la baja y cambiar fecha o cuenta. Rechazar hechos futuros alrededor de medianoche. |
| T-09 | Día libre, dos sesiones, sustitución, omisión, reprogramación y extra. Mantener previsión y sumar solo ejecuciones vigentes. |
| T-10 | Comparar nueve recetas y 27 ingredientes del HTML con unidades, g y ml. La primera receta debe producir 260 kcal, 23 g de proteína, 30 g de carbohidratos y 3 g de grasas según redondeo original. |
| T-11 | Probar 42 posiciones iniciales, semanas distintas, objetivos por perfil, recarga, compra vacía, suficiencia y déficit. Cambiar receta sin alterar consumos previos. |
| T-12 | ELO 1200→1340 hacia 1500 = 46,67 %. Tiempo 35→24,5 hacia 20 = 70 %. Acumulado 182/420, etapas 6/12 y frecuencia 3/4. Comprobar historial, privacidad, sin límite y sin puntos automáticos. |
| T-13 | Recorrer seis secciones en móvil y escritorio, cambiar temporada, abrir 75 Hard, consultar gráficos, fotos y estados de error. |
| T-14 | Simular comandos, reintentos, reinicios, cambios de nombre, horarios, cancelaciones y finalización. Un aviso por destinataria y evento válido. |
| T-15 | Ensayar copia, restauración y recuperación de escrituras posteriores al corte. Conciliar antes de reactivar. |

## T-16 · Capacidad local

2026-12-11 · FQ-03-01. Ejecutar en PowerShell desde la raíz con PostgreSQL 17 en PATH.

~~~powershell
.\.venv\Scripts\python.exe -B tests/check_sql.py --capacity
~~~

Ensayo correcto en clúster efímero. tests/sql/capacity.sql mide pg_total_relation_size de las tablas de fitquest (incluye índices). Tres perfiles durante 365 días, por persona y día 20 hábitos, 20 movimientos, 6 comidas planificadas y registradas con texto sintético de 800 caracteres, 1 sesión prevista y ejecutada, 8 avisos y 1 revisión. Total 27 385 856 bytes, incremento 26 525 696 bytes. Las 1 095 referencias ficticias de foto agregaron 212 992 bytes. Sin binarios, catálogos completos, otros esquemas ni crecimiento por actualizaciones. Valores aproximados sujetos al orden de los UUID. ROLLBACK, migraciones, integridad y permisos locales superados. Sin validación de proyecto remoto.

## Registro de validación

| Fecha | Caso y tarea | Método y evidencia | Resultado |
|---|---|---|---|
| 2026-12-11 | FQ-00-01 | Inspección estática de README raíz, README del frontend, lista histórica, código y HTML externo. | Planificación documentada. Sin validar ejecución ni fórmulas reales de Sheets. |
| 2026-12-11 | T-00 · FQ-00-01 y FQ-00-02 | PowerShell comprobó destinos de enlaces y referencias contra definiciones únicas. Git status con todos los archivos nuevos frente al estado limpio inicial. | Superada. 21 enlaces válidos, 25 tareas, 12 decisiones, 16 casos y únicamente los ocho archivos autorizados. |
| 2026-12-11 | FQ-01-01 y FQ-01-02 · T-01 a T-03 | Windows, [versiones y límites](BASELINE.md). Comandos siguientes desde la raíz. | 10 pruebas Python y 3 Node superadas. Caracterización de 1.0. T-02 reproduce un fallo de idempotencia, aún pendiente como criterio de 2.0. |
| 2026-12-11 | FQ-01-02 · demo | Compilación Vite temporal y cliente Flask en memoria | Demo OK. Portada, bloqueo de publicación de Visión, alta, consulta y once rutas JSON. Sin navegador ni conexiones reales. |
| 2026-12-11 | FQ-02-01 y FQ-02-02 · T-01 a T-04 | Windows y Python 3.14.3 en .venv, Node 24.13.1. Antes del cambio pasaron 10 pruebas Python, 3 Node y demo. | Después pasaron 21 Python (11 nuevas en tests/test_stage2.py), 3 Node, demo con Vite y pip check. |
| 2026-12-11 | T-04 · Contratos | Comparación puntual con keep_alive.py del commit de BASELINE mediante dos clientes Flask y las mismas hojas sintéticas. | Coinciden rutas, métodos, estados, JSON y filas del diario en 19 GET y 4 POST de API y /ping. Fotos y Visión probaron POST inválido (400). El filtrado de latest con varios perfiles se comprueba aparte como corrección. |

La suite compara el comando de pasos con el POST real de Flask, prueba claves por consulta, caducidad, vaciado, aislamiento por aplicación, lecturas fallidas o parciales y escrituras del adaptador. Dos on_ready simulados inician cada uno de los diez bucles una sola vez. Se construyó el cliente real de discord.py sin conectar. Sin entregas, credenciales, Sheets, OAuth, navegador ni validación de fórmulas remotas. T-02 sigue caracterizando duplicidades conocidas.

## Repetir la referencia

Desde la raíz en PowerShell. El entorno local ya existe. En una copia nueva crearlo con Python 3.14 mediante los dos comandos siguientes y preparar el frontend según el README.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
~~~

Para verificar la etapa actual con el entorno preparado usar los siguientes comandos.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
node --test tests/hard75.test.mjs
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B tests/demo.py --check
```

Para revisión manual ejecutar `.\.venv\Scripts\python.exe -B tests/demo.py` y abrir http://127.0.0.1:8080. Comprobar la banda DEMO LOCAL. Registrar 10 pasos en Registro → Físico, guardar y consultar http://127.0.0.1:8080/api/latest para ver 8 puntos. Usar solo valores ficticios. Ctrl+C termina la sesión y se pierde el estado. Requiere Flask, pytz, Node y las dependencias locales ya instaladas del frontend. La demo compila en una carpeta temporal, sustituye perfiles, desactiva subidas y solo permite POST de registro. El ranking es fijo, los demás catálogos están vacíos y no se ejecutan tareas programadas.

T-05 a T-07 con cobertura local parcial, T-08 a T-15 pendientes. Añadir fecha, tarea, entorno, comando o método, resultado, limitaciones y referencia segura por sesión. No adjuntar salidas sin depurar.

## 2026-12-11 · FQ-03-03 · Ensayo físico local

Desde la raíz en PowerShell, con initdb, pg_ctl y psql de PostgreSQL 17 en PATH y btree_gist disponible. El script crea su propio clúster temporal en loopback, usa un puerto libre y un secreto efímero y detiene la instancia al salir. No acepta destinos externos.

~~~powershell
.\.venv\Scripts\python.exe -B tests/check_sql.py
~~~

- Resultado en Windows, PostgreSQL 17.3. Aplicación de 4 migraciones, ROLLBACK sin restos de esquema y aplicación de nuevo en una transacción confirmada. 45 tablas con RLS. Ensayo final correcto. Se necesitó ejecutar initdb fuera del entorno restringido por la creación del proceso local.
- T-05 parcial. Cuatro identidades simuladas, cuenta inactiva, ausencia de identidad, acceso propio y meta compartida sin historial ajeno. Bloqueo de escrituras de cliente, mezcla de recetas y lectura de recursos internos. Solo metadatos de fotos. Sin Auth, sesiones ni Storage reales.
- T-06 parcial. Doble inserción sintética con claves estables y ON CONFLICT DO NOTHING conserva una referencia, una entrada con cero y doce movimientos únicos. Falta probar el importador completo, detección de cambios y conciliación con fuente autorizada.
- T-07 parcial. Calendario 2027 de 365 días, rechazo de huecos y solapamientos, ejercicio histórico sintético con 6 periodos de 6 puntos, total 36 y participante sin movimientos en cero. Bloqueo de registros futuros, dos previsiones en la misma fecha y metas sin puntuación automática. D-09 pendiente.
- Regresión antes y después del bloque local. 21 pruebas Python, 3 Node y demo OK. No se ejecutó SQL en ninguna base preexistente. Los archivos tests/sql solo sirven para el clúster descartable.

2026-12-11 · FQ-03-01 · check_sql.py ejecutó la consulta previa en el clúster local simulado antes de las cuatro migraciones. SQL, rollback, integridad y permisos superados. Verificación remota pendiente.
2026-12-11 · Preflight remoto reportado por la usuaria. PostgreSQL 17.12, esquema libre, Auth y roles presentes, permiso CREATE confirmado. btree_gist no instalada. Migraciones pendientes.

2026-12-11 · FQ-03-01. tests/check_sql.py aplicó el lote combinado de scripts/prepare_dev.py en PostgreSQL temporal tras probar ROLLBACK. Pasaron estructura, integridad y permisos locales. En SQL Editor se esperan 45 tablas, 45 con RLS, vista presente y sin acceso anónimo. Validación remota pendiente.
2026-12-11 · Ejecución remota del lote comunicada sin errores por la usuaria. El lote incluye comprobaciones antes del COMMIT. Sin inspección independiente de la fila final ni pruebas de Auth remoto.
2026-12-11 · T-05 parcial. check_sql.py ejecutó dos veces dev_profiles.sql en PostgreSQL local. Cuatro perfiles, un rol admin, integridad y permisos superados. Sin validación remota.

2026-12-11 · T-05 parcial. tests/check_sql.py superado en PostgreSQL temporal con cuatro migraciones y scripts/dev_privacy.sql. Verifica cuatro identidades simuladas, perfiles, mediciones, metas privadas y compartidas, permisos de escritura seleccionados, exclusión anónima y reversión. En fitquest-dev ejecutar el bloque completo antes de cargar registros. Éxito sin filas. Pendientes panel y sesiones Auth reales.

2026-12-11 · T-05 parcial. Error remoto 23514 al usar current_date. tests/check_sql.py pasó con el script corregido en condiciones normales y con sesión Pacific/Kiritimati y perfiles Pacific/Honolulu en transacción descartable. Falta repetir en fitquest-dev.

2026-12-11 · T-05 parcial. La usuaria confirmó éxito sin filas de dev_privacy.sql corregido en fitquest-dev. Cuatro identidades simuladas. Falta probar sesiones reales de las cuentas ficticias.

2026-12-11 · Diagnóstico MCP. curl recibió HTTP 200 con transferencia chunked inválida en metadatos públicos. Origen del fallo sin determinar. Sin acceso autenticado.

2026-12-11 · MCP. Metadatos públicos por HTTPS con inspección de Avast. curl recibió 200 y 267 bytes con gzip. Sin esa cabecera falló la lectura chunked. Causa sin confirmar.

2026-12-11 · MCP. La usuaria confirmó el mismo fallo de descubrimiento OAuth con la cabecera gzip temporal en Codex.

2026-12-11 · T-05 parcial. Pasaron 25 pruebas Python (4 nuevas con dobles de Auth) y 3 Node. Ejecutar scripts/check_dev_auth.py en terminal interactiva con identificador y clave publicable de desarrollo, luego las cuatro contraseñas ficticias ocultas. Esperar 4/4 OK. Comprueba identidades distintas por /user y aceptación del cierre local. No verifica revocación inmediata del JWT, acceso cruzado real ni Storage. Solo registrar resultado depurado.

2026-12-11 · T-05 parcial. La usuaria confirmó 4/4 OK en scripts/check_dev_auth.py contra fitquest-dev. Cuatro inicios de sesión reales de prueba, identidades distintas verificadas y cierre local aceptado. El aislamiento RLS se probó por separado con roles simulados. Pendientes rechazo de sesión inválida en servicio, autorización de extremo a extremo y archivos.

### T-05 · FQ-03-05 · 3C · 2026-12-11

- Pasaron 29 pruebas con `.\.venv\Scripts\python.exe -B -m unittest discover -s tests` y 3 con `node --test tests/hard75.test.mjs`. En test_demo_auth.py se probaron cuatro cuentas, rechazo de credenciales y orígenes incorrectos, lecturas y registros cruzados, aislamiento de caché entre clientes, caducidad, fallo de red y reutilización de cookie tras salir.
- Pasaron ESLint en los cinco archivos JS/JSX modificados, compilación temporal Vite y `tests/demo.py --check`. Chrome con perfil temporal y Auth simulado completó acceso, Inicio, recarga, Registro, salida y 401 sin sesión. Sin pruebas SQL nuevas ni acceso a servicios externos del proyecto.
- Pendiente recorrido manual. Desde la raíz ejecutar `.\.venv\Scripts\python.exe -B tests/demo_auth.py`. Introducir Project ID y clave publicable de fitquest-dev en la terminal. Abrir http://127.0.0.1:8081/ y probar las cuatro cuentas por separado. Sin sesión, /api/latest debe devolver 401. Con demo1, recargar y registrar pasos ficticios. /api/latest?user=demo2 debe devolver 403. Salir y verificar 401. Entrar como demo2 y comprobar que /api/latest no contiene el registro anterior. Repetir con demo3 y admin. Salir y detener con Ctrl+C. No guardar credenciales ni respuestas privadas.

### T-05 · FQ-03-05 y FQ-03-06 · 2026-12-11

La usuaria aprobó 3C tras el ensayo web. No se atribuyen resultados manuales individuales no informados.

3D local. Con `.\.venv\Scripts\python.exe -B tests/check_sql.py --storage` pasaron migraciones y regresiones previas, rol con conexión limitada en PostgreSQL 17.3 temporal, cuatro identidades simuladas, bloqueo de perfil inactivo incluso con caché, denegación cruzada HTTP y SQL, prohibición de cambiar temporada, fecha futura, lote duplicado, fallo de segunda fila con reversión total, reenvío sin doble puntuación, edición con una revisión y recuperación tras recrear Flask y la conexión. Se corrigió una expectativa de orden entre hábitos. Pasaron 29 pruebas Python, 3 Node, demo anterior y compilación temporal 3D.

Pendiente 3D remoto con permiso explícito. En fitquest-dev verificar configuración y rol, entrar con demo1, guardar pasos ficticios dos veces en un mismo día, comprobar una sola fila y un solo movimiento. Reiniciar, editar, revisar historial y confirmar aislamiento desde demo2, demo3 y admin. No ejecutar sobre producción ni usar datos reales.

## Guía de ejecución · 2026-12-12

Desde PowerShell en la raíz del repositorio. Se necesitan PostgreSQL 17 con initdb y pg_ctl en PATH, Node y las dependencias ya instaladas de la interfaz. Si falta psycopg en un entorno nuevo, ejecutar `.\.venv\Scripts\python.exe -m pip install -r requirements-dev-db.txt`. No iniciar el bot ni el servidor habitual.

### Recorrido A · Laboratorio completo sin servicios externos

1. Ejecutar `.\.venv\Scripts\python.exe -B tests/demo_local.py`. La primera vez crear y confirmar una clave privada local de 20 a 80 caracteres ASCII e introducirla en arranques posteriores. No reutilizar la de Supabase. No guardar datos reales.
2. Abrir http://127.0.0.1:8082/ y usar uno de los cuatro alias y su código temporal mostrado en la terminal. Los códigos cambian con cada arranque.
3. En Inicio revisar los intervalos. En Registro guardar pasos, recargar, cambiar de fecha y corregir. En Plan programar una sesión. Completar o sustituir en Registro. Probar una segunda sesión libre y anularla. Solo la ejecución vigente cuenta.
4. En Plan → Nutrición seleccionar una receta para una posición, comprobar compras y registrar consumo o sustitución en Registro. En Más → Metas crear una meta y añadir una medición. Probar Perfil y Visión con datos ficticios. demo2 tiene una configuración sintética de 75 Hard.
5. Cerrar sesión, detener el servidor con Ctrl+C, volver a iniciar con la misma clave y un código nuevo y comprobar persistencia y aislamiento. La base local se conserva. Si está en uso, detener su servidor original. No eliminar archivos de PostgreSQL ni iniciar dos copias.
6. Para volver al estado de 3C ejecutar `.\.venv\Scripts\python.exe -B tests/demo_auth.py` en 8081. Las entradas son independientes.

### Recorrido B · Configuración autorizada de fitquest-dev, solo 3D

1. Comprobar el nombre fitquest-dev en el panel. Conservar los cuatro perfiles de 3B. No repetir migraciones anteriores. En Connect buscar Session pooler, puerto 5432, y copiar solo el host. También se admite el host directo si hay conectividad. No usar la cadena URI, la dirección del dashboard ni la modalidad de transacciones.
2. Tras un intento fallido, consultar primero `.\.venv\Scripts\python.exe -B scripts/configure_dev.py --check`. Solo consulta el rol. Para configurar o verificar un rol activo ejecutar `.\.venv\Scripts\python.exe -B scripts/configure_dev.py`. Introducir Project ID, host y ruta a la CA de Supabase si corresponde. Enter selecciona las CA del sistema. Verificar TLS sin desactivarlo. Introducir en la terminal la contraseña postgres de la base de desarrollo y elegir una distinta para fq_dev_app. El asistente valida destino y precondiciones, aplica el lote 3D y comprueba el rol. No pegar secretos en el chat, comandos o documentación.
3. Si falla, comprobar en SQL Editor de desarrollo `SELECT rolcanlogin FROM pg_roles WHERE rolname='fq_dev_app';`. Si devuelve una fila, no repetir la creación. La verificación final puede fallar después de confirmar la transacción. Revisar el código de error sin exponer secretos. No ejecutar dev_features.sql, dev_modules.sql ni bootstrap.sql en Supabase.
4. Ejecutar `.\.venv\Scripts\python.exe -B tests/demo_db.py`. Dar Project ID, clave publicable, el mismo host y CA, y contraseña de fq_dev_app. Acceder a http://127.0.0.1:8083/ con las cuentas Auth de prueba. Para el recorrido usar solo datos ficticios y seguir T-05 de 3D. Este servidor conserva la interfaz 3C con persistencia de registros. El laboratorio ampliado usa 8082.
5. Para comprobar la corrección, consultar /api/latest?user=demo1 tras guardar dos veces el mismo día. Debe aparecer una sola fila por hábito. Reiniciar Flask y comprobar conservación, modificar a la baja y verificar el nuevo valor. Otra cuenta debe recibir 403 al pedir registros de demo1. Salir y detener con Ctrl+C.

### Evidencia local del 12 de diciembre

| Comprobación | Resultado y alcance |
|---|---|
| `.\.venv\Scripts\python.exe -B -m unittest discover -s tests`, `node --test tests/hard75.test.mjs tests/lab.test.mjs`, `tests/demo.py --check` | 29 casos Python, 6 Node y demo anterior superados. |
| `.\.venv\Scripts\python.exe -B tests/check_sql.py --storage` | Clúster temporal, configuración de rol real con SCRAM y acceso de prueba. T-05 a T-09 locales. T-06 solo conjunto fijo, huella y agregado incompleto identificado. T-07 suma de seis intervalos con signos distintos en un año pasado y 2027 sin hechos futuros. No acredita equivalencia de los catálogos reales. |
| Mismo ensayo SQL, T-10 a T-12 | Nueve recetas, 27 ingredientes, ficha histórica estable, objetivos aislados, semanas distintas, cinco tipos de meta y privacidad sin efecto de puntos. |
| Mismo ensayo SQL, T-13 y T-14 parciales | Visión de texto, lectura cruzada denegada, agenda, aviso de comida consumida excluido y reservas de entrenamientos reprogramados sin repetición. Sin archivos ni envíos. |
| `.\.venv\Scripts\python.exe -B tests/check_lab.py` y variante `--narrow` | Chrome con perfil temporal y PostgreSQL descartable. Flujo de acceso, seis secciones, pasos, sustitución, 42 posiciones nutricionales, compra, creación y medición de meta, Perfil, Visión, salida y reinicio del motor con comprobación de registros. Comprueba interacción, no fidelidad visual en dispositivos físicos. |
| ESLint y Vite | Código de interfaz modificado revisado y compilación de la demo. Sin despliegue. |

Incidencia de prueba resuelta. La primera comprobación en puerto fijo obtuvo la interfaz 3C. La automatización pasó a puerto efímero y cada demo tiene cookie y puerto diferentes. Los resultados locales no prueban disponibilidad de TLS, credenciales o permisos remotos.

2026-12-12 · T-05 · FQ-03-06. Tres pruebas aisladas en test_configure_dev.py superadas. Mensajes depurados, verificación TLS completa, modo de lectura y reanudación sin repetir lote. Falta diagnóstico remoto.

2026-12-12 · T-05 parcial. Consulta de catálogo en fitquest-dev mediante conector. 45 tablas y rol de ensayo ausente. Sin DDL.

2026-12-12 · T-05 parcial. Comprobación de solo lectura en fitquest-dev mediante el conector. 45 tablas con RLS, cuatro perfiles activos, sin diarios, hábitos ni temporadas. Rol fq_dev_app ausente. TLS local pendiente.

2026-12-12 · T-05 interactiva · Desde la raíz ejecutar `.\.venv\Scripts\python.exe -B tests/verify_dev.py` una sola vez con demo1 y demo2 vacías y sin uso concurrente. Usa los parámetros de demo_db, contraseña del rol y ambas de Auth. Deja un día de pasos en demo1 (2026-01-01), un evento de -8 y una revisión. Si falla, comprobar agregados antes de repetir. Remoto pendiente. Conector confirmó 45 tablas con RLS, 11 políticas del rol, 4 perfiles, 4 objetivos, 4 participantes, 22 hábitos y una temporada. SET ROLE denegado, cero días tras el intento. Local con Auth simulado 4/4 en check_sql.py --storage --flow, regresión --storage y 32 pruebas unittest superadas.

## Ensayo ampliado

2026-12-12 · T-05 confirmado por la usuaria. Verificación por conector antes y después de la ampliación en fitquest-dev, un día, una revisión y un único evento de −8. No repetir verify_dev ni configure_dev. Tras aplicar la migración se verificaron dos temporadas, seis periodos, ocho actividades, 108 ingredientes, 36 recetas, 24 horarios, 45 tablas con RLS y ejecución de las tres funciones de ensayo restringida frente a anon y authenticated.

Ejecutar `.\.venv\Scripts\python.exe -B tests/demo_db.py --extended` en terminal privada. Dar referencia de desarrollo, clave publicable, host de Session pooler, ruta CA y clave de fq_dev_app. En http://127.0.0.1:8083/ iniciar con una cuenta ficticia de Auth. Probar clasificación, planificar una sesión y una comida, guardar registro, crear meta privada, salir y comprobar aislamiento con otra cuenta. Reiniciar y comprobar persistencia. Esta verificación interactiva ampliada con Supabase está pendiente.

- T-06 y T-15 parciales. Tres ensayos con `tests/check_sql.py --sample` en clústeres descartables. De 500 filas, 451 fuera de alcance, 49 candidatas, 41 conciliadas, 8 apartadas en dos pares idénticos y dos divergentes. Segunda pasada cero altas. Cambio de puntos en memoria rechazado en los dos últimos ensayos. Restauración con pg_dump y pg_restore en otra base verificada fila por fila. En el tercer ensayo se recuperó una inserción sintética posterior a la copia y se repitió sin duplicarla. Faltan ediciones y bajas concurrentes. [Guía](PRODUCTION.md).
- T-07 a T-14 parciales. `tests/check_sql.py --storage` superó la ampliación, rechazo de reaplicación y pruebas de servicios. T-14 con vínculo simulado, caducidad, reutilización, colisión, identidad desconocida, bloqueo futuro y edición web de entrada del bot con control de versión. Sin Discord real.
- `tests/check_lab.py --remote-ui` y variante `--narrow` superadas en Chrome con compilación de interfaz Supabase, Auth simulado y PostgreSQL local tras reinicio. 34 pruebas Python y 6 Node superadas con los comandos de regresión indicados arriba.

ESLint superado en las dos entradas JSX modificadas. Git señaló finales CRLF de cambios anteriores. Con cr-at-eol no se detectaron errores.

## Validación del 13 de diciembre de 2026

- T-05, T-08, T-09 y T-13 · `tests/check_sql.py --storage` y `tests/check_lab.py --remote-ui` con y sin `--narrow`. Chrome de escritorio y estrecho con Auth simulado y PostgreSQL temporal. Validado el bloqueo de agua superior a 5, la rueda de 4.8 a 4.9, flecha hasta 5, persistencia tras reinicio, pasos exactos y sliders en Salud. Comprobación visual adicional en escritorio y contenedor de 375 px. La nueva interfaz aún requiere revisión contra Auth real tras reiniciar la demo ampliada.
- T-13 · Activación para demo1 y demo2 en la compilación ampliada. scripts/dev_hard75.sql aplicado en fitquest-dev solo para demo1 en días libres del 5 al 12 de diciembre. Verificados ocho días completos, 88 entradas, 16 sesiones y sin nuevos movimientos de puntos. Los laboratorios nuevos incluyen el ejemplo. No se modificaron laboratorios persistentes previos. Fotos sintéticas, rechazo de datos inválidos, futuro, duplicado y acceso cruzado. Comprobado el marcado en 75 Hard.
- T-06 y T-15 · `tests/check_sql.py --sample-habits` con lectura de las primeras 500 filas. 402 conciliadas, 37 de ellas sin puntuación, 38 excluidas y 60 apartadas en 22 grupos idénticos y 8 divergentes. Segunda pasada sin nuevas altas. Se rechazó el cambio simulado de origen y se restauró la copia con reaplicación única de un alta posterior. Los registros de la prueba acotada anterior son parte de esta muestra.
- T-14 · Prueba local con doble privado de transporte. Sin reserva si falta consentimiento, una confirmación correcta, una entrega incierta y ningún reenvío automático. Sin mensajes externos.
- Regresión · 35 pruebas Python, 6 Node y ESLint sobre los componentes JSX modificados superados. Sin prueba de despliegue ni aprobación para el corte.

## Validación del 14 de diciembre de 2026

- T-07 y T-08 · Migración incremental dev_diary aplicada exclusivamente a fitquest-dev. Verificación agregada de diez diarios antes y después, una temporada actual, doce bimestres, doce checkpoints y 46 tablas con RLS. Sin permisos directos de anon ni authenticated sobre preferencias. No repetir el lote.
- T-08 a T-11 · `tests/check_sql.py --storage` superado en PostgreSQL temporal. Incluye límites, versiones en conflicto, recuperación de sesiones omitidas, historial y preferencias privados, selección múltiple, totales manuales, consumo con y sin receta y rollback. La prueba del total directo detectó una consulta que devolvía una tupla vacía. Corregida y repetida con éxito. Los umbrales de puntos de la prueba local se escalaron para probar ambas direcciones con el nuevo mínimo de pasos.
- T-13 · `tests/check_lab.py --remote-ui` y `--remote-ui --narrow` superados en Chrome, Auth simulado y base temporal. Desde la semana se abre el diario, se sustituye una sesión, se prueban controles de Salud y agua, se elige una receta, se marca otra tarjeta, se añaden extras, se configura un hábito múltiple y se registra descanso. Comprobación tras reinicio de la base. Se retiró un ajuste duplicado de fecha que impedía iniciar la demo. La compilación del laboratorio ya usa la hora de Ciudad de México.
- Regresión · 35 casos Python y 7 Node superados, ESLint dirigido y diff --check con cr-at-eol sin errores. Pendiente revisión de la aplicación con Auth real en 8083, imágenes de referencia y datos ficticios. Los recorridos automáticos no certifican fidelidad visual.

### Plan por fases y ajustes visuales · 2026-12-14

- T-09 · `tests/check_sql.py --storage` superado. Alta, rechazo de solapamiento, edición y retirada de fase conservando la sesión. Edición, retirada y rechazo de ejecución posterior. Otra cuenta no puede consultar ni quitar la fase. Se mantienen las pruebas de sustitución, anulación, reprogramación, puntos y agenda.
- T-07, T-12 y T-13 · `tests/check_lab.py --remote-ui` y variante `--narrow` superadas. Chrome con Auth simulado y PostgreSQL temporal. Selección de periodo, cambio de semana y regreso a hoy, edición de fase, alta de sesión, sustitución desde Registro, creación de meta y distinción entre participante y administrador. Reinicio del almacenamiento verificado. Revisión visual local de Plan, lista de clasificación y formulario de Metas con capturas temporales.
- fitquest-dev · Tres fases y diez sesiones de ejemplo, dos el día del ensayo. Una sesión anterior conservada y cuatro movimientos de puntos antes y después. Políticas de lectura propia y de rol de desarrollo presentes en las tres tablas de planificación. El asesor de seguridad indica [RLS sin políticas](https://supabase.com/docs/guides/database/database-linter?lint=0008_rls_enabled_no_policy) en otras tablas y [protección de contraseñas filtradas](https://supabase.com/docs/guides/auth/password-security#password-strength-and-leaked-password-protection) pendiente. Revisar antes del corte sin abrir accesos por defecto.
- Regresión · 35 pruebas Python, 7 Node, ESLint dirigido y comprobación de espacios de Git superadas. Pendiente revisión visual de la usuaria con Auth de desarrollo.

2026-12-14 · T-08/T-13 · Registro. Pasaron `tests/check_lab.py --remote-ui` y la variante `--narrow` con Auth simulado y PostgreSQL temporal. Se compararon posición horizontal y ancho de meta, barra y valor en pasos, agua y alimentación limpia. Se probó quitar la puntuación cero y borrar ánimo, sueño con calidad asociada y siesta por separado. ESLint de ambos componentes y 7 pruebas Node superadas.

### 2026-12-14 · Actividad, Nutrición, Salud y Hábitos

- T-08 a T-11 y T-13 · Pasaron `tests/check_sql.py --storage`, `tests/check_lab.py --remote-ui` y la variante `--narrow` en PostgreSQL temporal y Chrome con Auth simulado. Comprobadas sustitución en una fila, exterior, distancia, notas plegables, selección de recetas, candado, corrección a cero y restauración del cálculo, extras y alta de un hábito múltiple sin perder un borrador anterior. Se verificó persistencia tras reiniciar.
- Revisión visual con datos sintéticos. Corregido un desplazamiento horizontal al abrir el segundo menú de recetas en un panel estrecho. Se añadió comprobación de límites a 390 px. 35 pruebas Python y 9 Node superadas. ESLint dirigido sin errores. Falta la revisión de la usuaria en 8083.

### 2026-12-14 · Cuentas y tarjetas de sesión

- T-05 y T-09 · Pasó `tests/check_sql.py --storage`. Se rechazaron el cambio de participante sin privilegios, una contraseña incorrecta, una pestaña desactualizada y el acceso cruzado. Salir revocó ambas sesiones simuladas. Se probaron la edición libre y vinculada, el regreso de sustitución a completada, conservación del sol, recálculo de minutos, conflicto de versión, fecha distinta, futura y sesión anulada.
- T-08 y T-13 · Pasaron `tests/check_lab.py --remote-ui` y `--narrow` con Chrome, Auth simulado y PostgreSQL desechable. Se verificaron los valores de Registro al alternar cuentas desde la cabecera, el segundo acceso sin pedir contraseña, alta y edición de ambas clases de sesión, desactivación al revertir el valor, etiquetas, omisión y restauración. Tras reiniciar PostgreSQL se confirmaron las duraciones y el exterior.
- Pasaron 35 pruebas Python, 9 Node, ESLint dirigido y la revisión de espacios de Git. Falta la revisión interactiva en 8083 con autenticación de desarrollo.

### 2026-12-14 · Nutrición, Salud, Hábitos y Descanso

- T-08, T-11 a T-13 · Pasaron `tests/check_lab.py --remote-ui` y `--remote-ui --narrow` con Auth simulado y PostgreSQL temporal. Se comparó posición y ancho de los seis selectores al elegir receta y marcar consumo. Se comprobó el color del candado, la ausencia de campos bloqueados, la conservación del ajuste y la restauración del cálculo.
- Chrome verificó captura y borrado de porcentajes, campos de masa y texto, grupos de una y dos tarjetas, alta desde Metas con un borrador pendiente, regreso a Registro y apertura de la configuración tras guardar. Se comprobó el sueño inicialmente vacío, borrado conjunto y persistencia sin calidad implícita tras reiniciar.
- T-08, T-10 y T-11 · `tests/check_sql.py --storage` superada, incluida una meta de cuatro comidas limitada a una fecha y cuenta, y lectura aislada de preferencias. Pasaron 35 pruebas Python, 9 Node, ESLint dirigido y revisión de espacios de Git. No se probó el servidor remoto.

### 2026-12-14 · Plan, navegación y ejemplos

- T-09 y T-13 · Pasaron `tests/check_lab.py --remote-ui` y la variante `--narrow` con Chrome y PostgreSQL temporales. Se creó una sesión con minutos no redondeados en la hora de inicio, se añadió una segunda y se editó por separado. Comprobados el acceso por foco, la apertura desde la semana, cancelar, mover a mañana y volver a hoy. Se verificaron ocultación y reapertura de la barra en escritorio y ausencia del botón en móvil. No se simuló el paso físico del ratón.
- T-07 y T-13 · Verificadas en pantalla ambas secciones de logros y las etapas actual y final del Timeline de ejemplo. Los controles de prueba esperan a que termine el guardado y comprueban los títulos sin depender de su transformación visual a mayúsculas.
- Pasaron 35 pruebas Python, 9 Node, ESLint dirigido y revisión de espacios de Git. Inspección de estructura y conteos de Sheets en modo lectura. Sin pruebas en producción ni escrituras remotas.

### Discord y disparadores

La matriz histórica del 14 de diciembre describe 1.0 y el estado previo a la etapa 10. Para la entrega posterior consultar [revisión 6–10](#revision-6-10).

2026-12-14 · T-04 y T-14. Una consulta autenticada de solo lectura a [Get Gateway Bot](https://docs.discord.com/developers/events/gateway#get-gateway-bot) devolvió HTTP 200 con dirección de conexión. No se abrió WebSocket ni se arrancó el cliente. No acredita que haya un proceso escuchando, acceso a canales, permisos de publicación o recepción de eventos.

En 1.0 bot.py responde en el canal de origen. Las tareas de tasks.py se inician desde on_ready, comprueban la hora de Ciudad de México cada minuto y requieren cliente conectado y canal disponible. En 2.0 se conserva la entrada anterior sobre Sheets. La última columna indica el estado separado del laboratorio PostgreSQL, sin transporte de Discord activo.

| Mensaje o resultado 1.0 | Disparador interactivo | Automático 1.0 y canal | Servicio 2.0 en ensayo |
|---|---|---|---|
| Confirmación de hábitos y puntuación | agua:, pasos:, ejercicio:, calorias:, sueño:, duolingo:, lectura:, celular:, dientes:, ducha: | — | Vínculo y escritura por identidad simulados |
| Confirmación de mediciones | peso:, cintura: | — | Registro privado, sin respuesta conectada |
| Ranking semanal y total | !ranking y !total_ranking | — | Consultas web y periodos, sin comando conectado |
| Mini reto | !mini_reto | Diario 05:00 · retos | Retos de ensayo |
| Reto semanal | !reto_semanal | Lunes 05:00 · retos | Retos de ensayo |
| Cierre, resultados y asignaciones | !finsemana | Lunes 06:00 · retos | Cierre simulado, D-09 pendiente |
| Bingo con imagen | !bingo | Miércoles 05:00 · retos | Tablero de ensayo, sin publicación |
| Validación y puntos | Reto semanal completado, ID · Mini-reto completado, ID · BINGO clave | Revisión de retos semanales diaria 23:45 · retos, solo si hay resultados | Validación de ensayo, sin automatización activa |
| Conteo de registros faltantes del día anterior, sin rellenar | — | Diario 07:00 · sistema-bot | Pendiente |
| Aviso de registro, una de seis variantes | — | Diario 23:00 · registro-diario | Pendiente |
| Estadística personal | !stats | Diario 23:30 · estadisticas | Perfil web, sin envío |
| Logros y bonificaciones | !logros | Domingo 23:00 · estadisticas, según resultados | Desbloqueo parcial, falta paridad del catálogo |
| Resumen semanal | !resumen | Domingo 23:59 · estadisticas | Sin envío |
| Sugerencias, subir meta y ayuda | !sugerencias · !subirmeta hábito · !help | — | Sin comandos conectados |
| Avisos privados de comida o entrenamiento | Ausentes en 1.0 | — | En el minuto programado del perfil, pendiente y con hora, vínculo, consentimiento y categoría activa. Reserva y transporte simulados |

La medición tiene precedencia sobre hábitos en mensajes mixtos. El código de ejecución incluye !finsemana aunque no figure en !help. El inventario cubre disparadores y destinos, sin afirmar equivalencia del contenido, los sorteos o los importes reales. La vinculación y el transporte de 2.0 aún requieren integración antes de sustituir al bot anterior.

### T-17 · Perfil y revisión conjunta del 14 de diciembre de 2026

- 38 pruebas de Python con unittest discover -s tests y 12 de Node con node --test tests/hard75.test.mjs tests/lab.test.mjs. Pasaron ESLint dirigido sobre features, App, devAuth, Topbar, Mas, api y useApi. Sin prueba en producción.
- T-05. Acceso, caducidad absoluta pese a la rotación, cierre, fallo de conexión, cabecera de otra cuenta, denegación de enumeración y separación de caché con Auth simulado. En 8083 queda verificar credenciales reales de ensayo, rotación al guardar y recuperar foco, aviso cinco minutos antes del límite, caída de red y cierre de todas las cuentas.
- T-08 a T-14. tests/check_sql.py --storage pasó con cuatro migraciones, permisos y reversión en PostgreSQL temporal. Incluye rechazo de 101, aceptación de 100, guardado por debajo del máximo, versión obsoleta, nueva puntuación y eliminación sin residuos, rechazo de puntos personales, preferencias de recordatorios y separación entre cuentas. También se verificó la edición de planificación sin alterar la ejecución y los cuatro macros derivados de consumos y extras.
- T-13 y T-17. tests/check_lab.py --remote-ui y su variante --narrow pasaron con Chrome a 1366 y 420 px, servidor y PostgreSQL temporales y autenticación simulada. Se comprobó la edición de la segunda sesión desde el día, ausencia de controles semanales, calendario de 42 posiciones sin desbordamiento, elección de comida, compras, Perfil, previsualización del reporte, selección de media móvil, ajustes, acceso desde Metas y persistencia tras reiniciar. Las solicitudes observadas no contienen el parámetro user ni rutas de enumeración. Se comprobó el cálculo de media móvil con ceros y huecos, unidades compatibles y días consecutivos entre años. Pendientes la descarga manual y la revisión visual de comparaciones con historiales extensos.
- T-14. tests/test_discord_inventory.py comprobó 27 entradas de texto y las diez tareas 1.0 con reloj y canales ficticios. Cada tarea produjo la respuesta esperada en su canal en el minuto programado y ninguna en los minutos adyacentes. El transporte privado 2.0 se probó con doble, incluida la entrega incierta sin repetición. Ver [inventario](#discord-y-disparadores).

<a id="cierre-tecnico-3"></a>
### Cierre técnico de la etapa 3 · 2026-12-14

- T-05. La usuaria confirmó recarga, guardado de preferencias, salida y reingreso en 8083. Lectura agregada de fitquest-dev con cuatro cuentas confirmadas y activas, rol limitado, RLS habilitada en 46 de 46 tablas, seis periodos, evidencia de renovación y preferencias persistidas. Cero entradas de importación. La caducidad se comprobó en pruebas con reloj simulado. La consulta de estado complementa las pruebas de aislamiento previas.
- T-06. tests/check_sql.py --history-fixture pasó con datos sintéticos. Con --history se leyeron 617 filas de Datos, 12 desbloqueos y ocho referencias de fotos, contrastando con 50 claves del catálogo de logros y tres totales. Resultado de Datos con 585 capturas vigentes, 31 revisiones y una medición inválida apartada. Los 31 pares incluyen 23 idénticos y ocho divergentes, cuatro con puntos distintos. Sin descargar imágenes. Los datos de ensayo se eliminaron con el clúster.
- Primera pasada con 605 hechos vigentes y 480 movimientos. Segunda pasada con cero altas. Los tres totales anteriores cuadran antes de depurar. D-52 modifica un total sin cambiar posiciones. Cero diferencias sin explicar. Se rechazaron modificaciones y bajas simuladas en la fuente y cambios en los puntos de destino. Restauración con pg_dump y pg_restore en otra base y nueva comparación sin diferencias. Verificación del esquema, permisos y reversión de cuatro migraciones.
- Pasaron 43 pruebas Python y 12 de Node. Estas evidencias cubren FQ-03-01/02. No cubren la identidad definitiva, el contenido de archivos multimedia, la equivalencia de todos los catálogos ni el ensayo integral de corte de FQ-11.

<a id="competicion-4"></a>

## 2026-12-14 · T-07 · FQ-04-01/02

- `python -B tests/check_sql.py --catalog` en PostgreSQL temporal con lectura de catálogos y diario sintético. Importación repetida sin duplicados de 50 logros, 42 retos, 10 recompensas y 13 castigos. Comparación con el evaluador 1.0 en el diario de prueba. 28 logros tienen reglas automáticas compatibles y 22 conservan criterios sin evaluación automática de referencia. No se certifica una nueva regla para esos 22 ni se importan datos reales a Supabase.
- `python -B tests/check_sql.py --storage` sin Sheets. Corrección desde el rol limitado, avisos de semana, periodo y año solo a participantes, reversión y cambios intermedios silenciosos, suma anual, archivo al terminar, asignaciones intactas y cierre repetible. Restauración de logros sin puntos retroactivos, bono una vez, ajuste y reto semanal. Las diez líneas del bingo dan 20 puntos cada una en pruebas independientes. Rechazados clave sola en tablero poblado, casillas inválidas, repetición y segunda línea.
- `python -B tests/check_lab.py --remote-ui` y variante con `--narrow` en Chrome y PostgreSQL locales. Diagonal registrada desde Más, historial en Perfil y persistencia tras reiniciar la base. 43 pruebas Python y 12 de Node superadas. ESLint en features y Mas.jsx sin errores.
- Solo en fitquest-dev, tras ensayo local, scripts/dev_competition.sql y scripts/dev_competition_sample.sql aplicados. Se verificaron políticas y permisos del historial, 16 casillas activas, un logro con bono y el mismo conteo de movimientos y asignaciones. Sin cobros remotos durante la prueba. No repetir scripts.
- Revisión manual en 8083 con cuenta ficticia. En Más → Retos activos elegir cuatro casillas alineadas, registrar y consultar Perfil → Puntos. En Registro guardar 12 350 pasos y revisar Paso a paso en Más → Logros. Repetir la edición sin duplicar el bono. En una semana terminada cambiar puntos suficientes para invertir el primer lugar y revisar Perfil → Puntos. Los cobros de esta revisión sí persisten en desarrollo.

<a id="registro-5"></a>

## 2026-12-15 · T-08 · FQ-05-01/02

- `python -B tests/check_sql.py --storage` superado con PostgreSQL temporal. Flask y adaptador Discord con vínculo ficticio leyeron el mismo día, corrigieron parcialmente y rechazaron una versión obsoleta. Verificados un movimiento por hábito, sincronización del total manual de comidas, retirada de sueño y calidad, retirada de última opción de hábito múltiple sin puntuación residual, rechazo de identidad ajena y reversión de escritura parcial inválida. Se corrigió el presupuesto del ejemplo múltiple para probar el valor que esperaba la aserción.
- El mismo recorrido rechazó mañana, fecha inexistente y formatos ambiguos en lectura y escritura, incluido el caso de sesión SQL un día por delante del perfil. La ruta antigua de escritura queda bloqueada. La fecha de la interfaz se verificó a ambos lados de medianoche en Ciudad de México.
- `python -B tests/check_lab.py --remote-ui` y la variante `--narrow` superadas con Chrome local. El borrador de pasos sobrevivió al cambio de día. Una segunda escritura provocó un conflicto, se recuperó el borrador y ambos datos persistieron tras reiniciar PostgreSQL. Se usó un campo distinto del que edita después el recorrido para comprobar persistencia. Incluye cambio de perfil y aislamiento.
- `python -B -m unittest discover -s tests` pasó 43 pruebas. `node --test tests/hard75.test.mjs tests/lab.test.mjs` pasó 14. ESLint de features y Mas.jsx sin errores. Sin acceso a Discord real, Supabase ni Sheets. La equivalencia del transporte queda pendiente en T-14.
- Revisión en 8083 con una cuenta ficticia. Abrir el mismo día en dos pestañas. Cambiar pasos en la primera sin guardar y guardar agua en la segunda. Al guardar la primera, elegir «Conservar mis cambios», revisar y guardar de nuevo. Repetir modificando pasos en ambas. Esta vez debe bloquearse la recuperación. Revisar también un día anterior y el límite de hoy.

<a id="revision-6-10"></a>

## 2026-12-15 · Revisión 6–10

La [guía de ejecución](PRODUCTION.md) contiene los comandos. Usar los archivos de la rama de entrega. Las pruebas de escritura se hicieron con datos ficticios, sin conectarse a servicios de mensajería ni cambiar bases remotas.

| Prueba | Evidencia |
|---|---|
| T-01 a T-05 | 43 pruebas Python, 14 de Node, pip check y ESLint de features, Mas y useHard75. El flujo con Supabase Auth real de la nueva versión sigue pendiente de revisión. |
| T-06, T-15 | --history-fixture sobre PostgreSQL temporal. Ocho altas, cero al repetir, una revisión y restauración íntegra. La diferencia de puntuación esperada por D-52 quedó explicada. No equivale al corte. |
| T-07 a T-09 | --storage cubre ediciones por versión, conflictos, dos sesiones, sustitución y reprogramación, comprobación del historial competitivo, diario y cambios entre canales. |
| T-10 y T-11 | Se verificaron los nueve cálculos de referencia, 27 ingredientes, inserción y relectura de las 42 posiciones, sustitución sin duplicados, retirada de una comida y aislamiento de semana y perfil. Cambio de hora reflejado en agenda, rechazo de hora incorrecta y conservación de consumos previos. |
| T-12 | Cinco tipos, porcentajes de referencia, dos envíos del mismo avance con un solo incremento, rechazo de edición incompatible, archivo, reactivación, vínculos y privacidad de notas. Sin generar movimientos automáticamente. |
| T-13 | Chrome con --remote-ui en escritorio y vista estrecha, sesión ficticia y reinicio del clúster. Seis secciones, Perfil, gráficas, 75 Hard, cambios de cuenta. Fotos privadas y rechazo de fecha futura. Inicio y reglas de 75 Hard se leen por titular, sin devolver claves ajenas. |
| T-14 | tests/check_features.py y tests/check_discord.py con dos conexiones de aplicación, rol de tareas con LOGIN ensayado y transporte simulado. Alta, sustitución y caducidad de códigos, colisión, revocación, consentimiento, bloqueo de perfil delegado y denegación al rol de tareas de lectura directa de mediciones de Salud. |

### Discord 2.0 · T-14

| Interacción | Disparador o frecuencia local | Entrega prevista |
|---|---|---|
| Vinculación y ayuda | !vincular y !help | Mensaje privado. Perfil canjea el código y activa los avisos |
| Registro | Líneas con hábito y cantidad. Fecha opcional en formato ISO | Confirmación personal. Salud solo en privado. Ejercicio se guarda como sesión libre |
| Clasificaciones | !ranking y !total_ranking | Consulta privada de puntos compartidos |
| Retos | !mini_reto y diario 05:00, !reto_semanal y lunes 05:00 | Canal de retos. Publicación manual reservada a administración |
| Bingo | !bingo y miércoles 05:00 | PNG y código en retos. Confirmación por cuatro números en línea o desde Más |
| Cierre | !finsemana y lunes 06:00 | Resultados y asignaciones en retos |
| Registro pendiente | Diario 07:00 y 23:00 | Conteo sin nombres en sistema y recordatorio general en registro |
| Resumen y estadísticas | !stats y diario 23:30, !resumen y domingo 23:59 | Puntos y cumplimiento por privado |
| Validación de retos | Texto de 1.0 con ID y diario 23:45 para los semanales | Aviso personal, sin repetir cumplimiento |
| Logros | !logros y domingo 23:00 | Consulta personal y avisos de nuevos desbloqueos |
| Ajustes | !sugerencias y !subirmeta hábito | Requiere criterio configurado. Usa la regla y el bono de ajuste compartidos |
| Comidas y entrenamientos | Minuto de la actividad prevista y pendiente según zona del perfil | Privado si existe vínculo, consentimiento y categoría activa |

Se probó el callback de discord.py con red sustituida por dobles, mensajes repetidos, servidor equivocado, publicación de bingo, cobro único, mensaje de actividad con fecha y los diez horarios. Se recreó el proceso sobre la misma base para descartar repeticiones. Un timeout deja la reserva abierta. La redacción de mensajes es nueva y los resultados personales se envían en privado por D-62. Falta validar las entregas reales, permisos y destinos.

Consulta de solo lectura en fitquest-dev antes de la entrega. Cuatro perfiles activos, tres fases, once sesiones previstas, 24 horarios, 108 ingredientes, 36 recetas, cuatro configuraciones nutricionales, función de metas compartidas, RLS habilitada en tablas y acceso del rol a fases y preferencias. Sin función de vinculación instalada ni retos 75 Hard activos en la tabla de configuración. Los ejemplos de 75 Hard de 8083 provienen del cliente de ensayo. Sin escrituras ni activación externa.

<a id="ensayo-11"></a>
## 2026-12-17 · T-15 · FQ-11-01

- Regresión local superada. 43 pruebas Python, 14 JavaScript, ESLint de componentes revisados, --storage (incluido T-14 simulado), --history-fixture y check_lab.py --remote-ui --narrow con reinicio.
- [Comandos de producción](PRODUCTION.md). Compilación superada con aviso de tamaño del paquete principal de 776 kB. --release --browser probó esquema vacío, rollback, RLS, acceso con fq_app, origen HTTPS simulado, cookie, lecturas, alta inicial de objetivos, fotos de más de 64 KiB, denegación entre cuentas, administración y salida. Un intento de Chrome no superó la espera de login. Tras sincronizar el inicio con la carga del documento pasó el recorrido de las seis secciones y Nutrición. Sin Auth externo ni proxy real. No se ensayó manualmente el modo interactivo 8084.
- --release-history leyó 16 pestañas con identidades sustitutas. 605 hechos vigentes, 31 revisiones, una medición inválida apartada. 50 logros, 42 retos, 10 premios y 13 castigos. Dos de tres totales iguales a 1.0, orden intacto, cero diferencias sin explicar tras D-52. Cero altas al repetir y tras pg_dump y restauración a otra base. Rechazó cambios del origen y corrupción del catálogo.
- Conversión parcial de 42 metas, tres elementos de Visión, 12 hitos, 78 sesiones al expandir semanas y 179 publicaciones vencidas. Quedan dos hitos sin mapa, diez filas de Plan con semanas fuera de rango, 26 bingos sin tablero reconstruible y cuatro publicaciones vigentes al leer. Verificar actividad, fechas, ajustes de metas, resultados y continuidad de rachas. Ocho fotos y dos imágenes de Visión solo con referencia. Rachas, Estadísticas y clasificaciones son controles de origen, sin importación adicional de puntos.
- Pendientes el mapa real, la revisión de excepciones, las copias de archivos, la recuperación del alojamiento y el ensayo de Discord real descrito en [producción](PRODUCTION.md). No ejecutar el corte con esta evidencia parcial.

<a id="conciliacion-11b"></a>
## 2026-12-17 · T-15 · Conciliación ampliada y simulacro de corte

- --release-history --media con Sheets de solo lectura y cuentas sustitutas. Se verificaron 605 hechos, 31 revisiones y una medición apartada. Cero altas en segunda pasada y cero diferencias de puntuación sin justificar. Se mantuvo el orden de clasificación.
- Plan recuperó diez filas interpretadas por Sheets como fechas. Los rangos 1–4 y 7–10 coinciden con las fases y el calendario de 1.0. Resultaron 118 sesiones sin solapamientos de fase. Las 42 metas pasaron pruebas de evaluación a ambos lados del cambio de año. Se trasladaron 22 configuraciones de ajuste.
- Se reprodujeron las 20 filas de rachas actuales y máximas, positivas y negativas. Sheets ordenaba las capturas sin introducir días vacíos. Con última captura válida cambian ocho resúmenes positivos. Al aplicar continuidad por días naturales a las capturas depuradas difieren 16 respecto a la continuidad por entradas. Son comparaciones distintas. En 19 fórmulas negativas el rango terminaba en la fila 54 y ampliar la lectura cambia 11 rachas negativas. El conteo de cumplimientos también usaba solo las primeras 53 capturas. El recálculo no concede puntos.
- 12 hitos vinculados o generales y dos sin correspondencia aislados. 204 publicaciones vencidas, incluidos 25 bingos. Cinco seguían vigentes contando el bingo activo que la revisión anterior agrupaba con los demás. No se identificaron movimientos individuales de bingo en Datos. No se reconstruyeron tableros ni se añadieron bonos.
- Ocho fotos de cuatro fechas y dos imágenes de Visión descargadas solo en el ensayo temporal. Se restauraron diez copias y se comprobaron sus huellas. Pruebas ficticias de varias fotos del mismo día, Visión, denegación cruzada y rechazo de identificadores inválidos.
- 11D simulada con rollback sobre destino limpio, transferencia, repetición sin altas, comprobación de tablas, clasificación y restauración independiente. 11E probada con cliente local y sondeo interno WSGI. Sin prueba del proxy ni del alojamiento final. Sin mapa real ni corte autorizado.
- 48 pruebas Python y 14 JavaScript correctas. Pasaron --storage con T-14 simulado, --release --browser con Chrome y la validación local de recursos de scripts.check_deployment. [Comandos](PRODUCTION.md).

2026-12-21 · Revisión estática de prepare_release.py y PRODUCTION.md. El script imprime 001–005 sin conexión. Sin pruebas ejecutadas ni acceso a Supabase.

2026-12-21 · T-15 · La usuaria informa que vio los componentes nuevos en preview con resultado favorable y que check_deployment devolvió «Cliente y recursos comprobados». Sin confirmación del recorrido manual completo. Revisión estática de check_deployment y release_cutover sin repetir pruebas.

2026-12-21 · T-15 · Revisión estática de scripts/release_cutover.py, backend/release.py y tests/check_release.py. El destino es temporal y el mapa se contrasta con Datos, sin consultar Auth real. Sin ejecución de pruebas. Pendiente verificar D-70 en el ensayo.

2026-12-21 · T-15 · Consulta documental de precios y respaldos de Supabase Free. Proyecto y plan confirmados por la usuaria. Sin acceso al panel, pruebas ni verificación de uso o restauración.

2026-12-21 · T-15 · La usuaria comunica que completó las revisiones de Auth, esquemas expuestos y btree_gist. Sin valores confirmados de forma independiente. Revisión estática de bot.py y scripts/release_media.py. Sin consultas remotas ni pruebas ejecutadas.

2026-12-21 · T-15 · La usuaria confirma la consulta de lectura en fitquest. PostgreSQL 17.12, btree_gist en extensions, sin esquema fitquest ni roles fq_app y fq_discord. Sin repetición por el agente ni prueba de restauración del destino.

2026-12-21 · T-15 · 11C. Consulta agregada de solo lectura en fitquest. PostgreSQL 17.12, btree_gist en extensions, esquema y roles disponibles, cero cuentas, tablas públicas y objetos de Storage. tests/check_sql.py --release pasó con datos ficticios, pg_dump, pg_restore y repetición. Windows bloqueó initdb en el entorno restringido y el reintento autorizado terminó correctamente. Sin restauración remota ni acceso a Render o UptimeRobot.

2026-12-21 · T-15 · Revisión estática de dev_photos.py y release_media.py. JPEG 85 a máximo 1280 px en nuevas fotos y JPEG 95 sin reducción de dimensiones en el ensayo histórico. Estimación hipotética sin medir fotos reales ni ejecutar pruebas.

2026-12-21 · T-15 · D-73. Revisión estática sin localizar alerta existente. Pendiente probar con datos sintéticos ausencia de aviso por debajo del 90 % y aviso al alcanzar o superar el umbral, incluyendo el espacio de miniaturas y Visión. Sin pruebas ejecutadas.

<a id="media-11c"></a>
## 2026-12-22 · T-17 · FQ-11-01

- 53 pruebas Python y 14 JavaScript correctas. tests/test_private_media.py cubre WebP, orientación, metadatos, dimensiones, límite, contenido inválido, integridad, configuración, paginación, rechazo de redirecciones y umbral por debajo, en y sobre el 90 %. Pasaron build:release, check_deployment y ESLint de los dos JSX. Vite mantiene el aviso de tamaño del paquete principal de 776,57 kB.
- tests/check_sql.py --release --browser superado con PostgreSQL temporal, políticas de 007 sobre tablas simuladas, HTTP simulado y sesión por cuenta. Verificados lectura y rechazo cruzado, duplicados, galería histórica, Visión, aviso por rol y presentación en Chrome con aviso simulado. La primera restauración encontró public preexistente. El nuevo clúster temporal renombra ese esquema antes de restaurar. Se probaron base vacía, base poblada y recuperación de imágenes.
- En fitquest se consultaron solo metadatos y recuentos. Storage tenía RLS activa, sin buckets ni políticas, y los campos necesarios disponibles. Pendientes respaldo real, verificación de calidad con fotos autorizadas e integración remota. [Procedimiento](PRODUCTION.md).

2026-12-22 · T-17 · Comprobados --help de release_backup, utilidades PostgreSQL 17 y lectura de la CA local. Sin verificar cadena TLS del destino ni ejecutar la copia real.

<a id="roles-11c"></a>
## 2026-12-22 · T-18 · FQ-11-01

La usuaria confirmó capture y verify y notificó CalledProcessError en restore. La consulta de metadatos mostró referencias a roles ausentes del ensayo. Con permisos equivalentes en la base vacía, tests/check_sql.py --release reprodujo el fallo de pg_restore por rol ausente y pasó tras crear los roles locales sin inicio de sesión. Pasaron las seis pruebas de test_private_media.py, incluido el diagnóstico sin datos privados. La causa de la copia original sigue sin confirmación hasta reintentar con [PRODUCTION](PRODUCTION.md).

2026-12-22 · T-18 · La usuaria confirma que restore terminó correctamente con su copia inicial. Revisión remota de lectura posterior en fitquest con PostgreSQL 17.12, btree_gist en extensions, esquema y roles libres, cero cuentas y buckets. Revisado el generador sin aplicar el lote.

<a id="instalacion-11c"></a>
## 2026-12-22 · T-19 · FQ-11-01

La administradora informó 42P01. Verificación de solo lectura en fitquest. Coinciden las 50 tablas del lote, todas con RLS, 120 políticas, dos roles sin LOGIN, superusuario ni BYPASSRLS, 27 hábitos, 11 actividades, cero perfiles y cero buckets. Presente la tabla final de 005. Sin SELECT de anon ni authenticated sobre las tablas. La conexión de comprobación resuelve fitquest.profiles y no profiles. Sin la sentencia original no se atribuye el error a una causa confirmada.

Pasaron build:release con advertencia de tamaño, ESLint de devAuth.jsx, check_deployment y check_sql.py --release --browser. Chrome accedió, recargó con sesión válida y comprobó mediante observador que no se montó el formulario antes de recorrer las pantallas. Git remoto consultado con TLS de Windows. La rama actual contiene las revisadas y aventaja a main en 37 commits.

2026-12-22 · T-19 · Comprobación de destino con solo lectura antes de crear el bucket. No se detectó fitquest-media, políticas de objetos ni calendario. Revisadas las condiciones de 007 y 006. Git diff --check correcto. Sin cambios de código adicionales ni repetición del ensayo de navegador.

<a id="storage-007"></a>
## 2026-12-22 · T-20 · FQ-11-01

Pasó tests/check_sql.py --release con 204800 bytes en la base temporal, incluyendo aislamiento por cuenta y restauración. En fitquest se verificó el bucket privado exclusivo para WebP, RLS y ausencia de políticas previas. Se aplicó 007 por migración. Se comprobaron dos políticas de lectura e inserción para authenticated, resultado nulo de ambas funciones sin identidad y ejecución de la función de capacidad por fq_app, denegada a authenticated. El asesor señaló RLS sin políticas en legacy_archive y migration_records. No se ampliaron permisos. Pendiente prueba real con cuentas. Sin cuentas, perfiles ni temporadas, no se ejecutó 006.

2026-12-22 · T-20 · Revisión estática del acceso por contraseña y del requisito de correo confirmado. Sin flujo de activación identificado en devAuth.jsx. Sin pruebas de envío ni cambios remotos.

<a id="recuperacion-11c"></a>
## 2026-12-22 · T-21 · FQ-11-01

Pasaron 60 pruebas Python y 14 JavaScript, ESLint de las dos pantallas de acceso, build:release con aviso de tamaño y check_deployment. tests/test_auth_link.py usa dobles locales para alta, recuperación, denegación de origen y cuenta ajenos, enlace usado, perfil inactivo, errores y cierre de sesión. check_sql.py --release --browser pasó con Auth simulado en Chrome. Se verificó la retirada del fragmento, la confirmación desigual, el cambio y el retorno al acceso. Sin generación real, prueba del portapapeles personal, envío ni publicación.

2026-12-22 · T-21 · Revisada la comparación exacta de las cuentas de Datos en tests/check_release.py. No se ejecutó el ensayo privado ni se verificaron cuentas reales.

2026-12-22 · T-21 · Siete pruebas de test_auth_link.py correctas con dobles, incluida alta de dos cuentas sin confirmar ni copiar enlaces. Comprobado --help. Sin altas remotas por el agente.

<a id="perfiles-006"></a>
## 2026-12-22 · T-22 · FQ-11-01

- Coinciden los dos correos previstos y sus UUID distintos en Auth. Las cuentas siguen sin confirmar. Mapa privado bajo permisos del usuario local fuera de Git. Prueba de selección en test_release_guards.py, seis pruebas correctas. Se descartan las filas de la cuenta excluida y los dos hitos de D-70 sin modificar las hojas ni el límite físico histórico de las fórmulas.
- Pasaron --release-history --private-map y su repetición con --media. Se seleccionaron 592 de 617 filas, 579 hechos, 31 revisiones, una medición apartada, 30 metas y 11 hitos. Ningún hito aislado importado. Una diferencia explicada por D-52, mismo orden y cero diferencias sin justificar. Segunda aplicación sin altas, rollback y restauración correctos en destino temporal limpio. Diez imágenes verificadas y restauradas solo en local. Cinco publicaciones siguen vigentes.
- En fitquest se crearon los dos perfiles y se aplicó 006 una vez en la misma transacción, tras verificar el destino y las identidades. Se contrastaron alias y roles por cuenta. Una administradora, una participante, archivo 2026 y temporada activa 2027, seis bimestres, cuatro participaciones con fecha inicial de temporada y cinco horarios distintos por perfil. Cero diarios y movimientos de puntos. No se probó aún el corte sobre una base con estos perfiles y calendario preinstalados.

<a id="corte-preparado"></a>
## T-23 · 2026-12-22 · FQ-11-02

Pasaron 64 pruebas con `python -B -m unittest discover -s tests` y el ensayo temporal `python -B tests/check_sql.py --release`. Incluyen bloqueo por vigencia, conflicto de foto sin sobrescritura, construcción repetida del candidato, rechazo de calendario modificado, rollback y repetición sin altas con y sin perfiles. Pausa 1.0 revisada estáticamente en rama separada. Sin prueba del servicio Render ni del flujo integral de instalación en producción.

<a id="pausa-live"></a>
## T-24 · 2026-12-22 · FQ-11-01

Pausa Live confirmada por la administradora. Copia privada de RetosHistóricos verificada antes de retirar las seis filas abiertas. Las 211 restantes coinciden íntegramente. Pasó `tests/check_sql.py --release-history --private-map --media` con dos cuentas, 592 filas, 579 hechos, 31 revisiones, una medición apartada, cero altas al repetir, cero diferencias sin justificar y cero vigentes. Restauración local verificada. Revisión estática de Discord sin enviar mensajes. En 1.0 la ayuda anuncia publicaciones bloqueadas y el validador busca columnas Tipo de reto y Puntos asignables donde la hoja usa Tipo y Puntos.

## T-25 · 2026-12-22 · FQ-11-02

Instalación aislada de requirements-release.txt, importación de backend.release, análisis de los parámetros de Waitress y comprobación estática de recursos correctos en Windows. Sin conexión de producción ni prueba de despliegue en Render. La guía documenta la verificación pendiente en cada fase.

## T-26 · 2026-12-22 · FQ-11-02

Reproducido BackupError de pg_restore con la copia previa. El servidor local rechazaba pg_attver. Con D-83 se recuperó el respaldo en un clúster temporal, se verificó de nuevo su integridad y se procesó la selección guardada dos veces, con 579 altas y luego cero, sin diferencias injustificadas. Pasaron 65 pruebas unitarias. Consulta agregada de producción sin snapshot, registros diarios, puntos ni fotos. Sin reejecutar --apply.

## T-27 · 2026-12-22 · FQ-11-02

Tras ProgrammingError y APIError se verificaron cero registros de migración, diarios, movimientos y archivos en el destino. Tres lecturas consecutivas agrupadas coincidieron con la selección privada anterior. Pasaron 67 pruebas unitarias, incluidos reintento de HTTP 429, rechazo inmediato de 403 y diagnóstico SQL sin detalles privados. No se recuperaron los códigos originales. Falta validar la conexión interactiva al destino.

## T-28 · 2026-12-22 · FQ-11-02

La administradora confirmó ensayo, transacción y restauración final. Consulta agregada en producción con una instantánea, dos perfiles, 41 diarios, 462 movimientos, diez objetos y ambos roles sin LOGIN. Preparados directorio web reducido y build:release. En un PostgreSQL efímero con datos sintéticos, la activación permitió conectar con fq_app, conservó la contraseña al repetir y mantuvo fq_discord sin LOGIN. Falta activación real y validación web privada.

## T-29 · 2026-12-22 · FQ-11-02

69 pruebas unitarias correctas. PostgreSQL temporal con --storage y transporte simulado verificó comandos, bingo, diez horarios y recuperación de dos publicaciones pendientes del lunes una sola vez. Activación de rol con credenciales sintéticas y reconexión correctas. Lectura de producción con fq_app habilitado, fq_discord sin LOGIN, 30 mini-retos y 12 semanales, sin vínculos. Sin despliegue ni mensajes reales desde el asistente.

2026-12-22 · T-30 · FQ-11-02. Consulta de solo lectura confirma LOGIN para fq_app y fq_discord. No se comprobó el panel de Render ni la conexión real del bot.

2026-12-22 · T-31 · FQ-11-02. Pasaron tres pruebas de test_serve_fitquest.py, incluido el diagnóstico de nombres ausentes, similares, espacios y valores vacíos. Sin acceso al entorno de Render.

## T-32 · 2026-12-22 · FQ-11-03

Pasaron 71 pruebas de unittest (incluida renovación de credencial de diez minutos y caducidad a la hora), 14 de Node para laboratorio y 75 Hard, check_sql --release --browser y --storage en PostgreSQL temporal con servicios simulados, ESLint sobre src sin errores y build:release con aviso de tamaño. El lint de toda la carpeta encontró permisos insuficientes. Se verificaron aislamiento al reutilizar conexión y reinicio sintético. En producción se archivaron 11 logros, quedaron cero obtenidos y se conservaron los 462 movimientos y las sumas por perfil. No se midió la latencia autenticada en Render.
