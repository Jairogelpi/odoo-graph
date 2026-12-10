# Resultado de INV-00.13.3

Ensayos del 10 de diciembre de 2026 sobre Odoo Enterprise 20.0+e-20261202 y PostgreSQL 17 en Docker. Se usaron fixtures sintéticos de `inv00_lab`, un proveedor de completaciones local, dos workers HTTP y el scheduler de Odoo. El reinicio abrupto de PostgreSQL se investigó en un contenedor separado, con el esquema del diario y los marcadores y una tabla empresarial sintética. Se preservó el addon de INV-00.13.2 y sus artefactos.

## Capacidades comprobadas

| Familia y operación | Testigo u origen independiente | Decisión para Explorer |
|---|---|---|
| MCP, escritura inscrita | Petición HTTP nativa, lectura SQL por registro y marcador confirmado | Habilitable para columnas inscritas y para la variante de actualización probada |
| Chat interactivo, escritura tras confirmar | Inicio y reanudación HTTP nativos, callbacks firmados, llamada correlacionada y testigo SQL | Habilitable para la ruta de confirmación y escritura comprobada |
| Acción IA síncrona, escritura indirecta | Acción y herramienta de código nativas, sin pasar por la herramienta MCP de actualización. Dos pedidos y dos campos en la operación probada | Habilitable para escrituras ORM inscritas |
| Cron, escritura indirecta | Worker cron real, acción síncrona y SQL externo a la escritura | Habilitable para tareas inscritas y columnas probadas |
| Campo IA almacenado | Llenado nativo de una columna temporal con valor verificado por SQL | Habilitable para asignaciones ORM como la probada |
| Callback de automatización y callback delegado | Atribución anterior comprobada en INV-00.13.2. La nueva instrumentación incorpora los puntos de entrada | Mantener el alcance de INV-00.13.2 hasta repetir ambas rutas con el addon nuevo |
| Alta y baja | Registro sintético propio del addon, creado y eliminado bajo contexto de laboratorio | Acotadas al modelo sintético. Relectura de una baja histórica reservada al operador SQL mientras falte acceso verificable al registro eliminado |
| Relación muchos-a-uno | SQL verificó la clave al tiempo que el marcador identificó el campo | Habilitable como cambio de campo relacional. La consulta excluye el valor de la clave y la reconstrucción de aristas |
| Cálculo diferido | SQL verificó la escritura inicial y el recálculo de la columna derivada; el recálculo produjo otra versión de la misma fila antes del commit | Atribución histórica desconocida en este caso, incluida la escritura inicial cuya versión fue sustituida |
| Efecto externo | Receptor local confirmó una recepción HTTP 202 después del commit | Deshabilitado para atribución automática. Aplicación por el receptor desconocida |

La sonda escribió en ventas, compras, inventario y contabilidad. Usó campos de referencia acotados, sin validar ciclos completos de negocio. Las pruebas sobre creación y eliminación no ejercitan cascadas de modelos empresariales. El monitor solo evalúa registros, columnas, actores y tareas inscritos. Las escrituras fuera de contexto y los campos calculados sin vínculo de flush conservan estado desconocido.

## Identidad y consulta

Cada efecto tiene un ID lógico de operación, la ejecución, el actor solicitante, el principal del punto de entrada, el principal de escritura y, para columnas observadas, el principal del flush. La herramienta se une mediante su ID y su llamada nativa cuando existe. El addon ejecuta las comprobaciones de modelo, registro y campo para el principal sin elevación y conserva por separado el indicador de elevación efectivo. El resultado técnico no resuelve la política de toda la operación.

Un trigger diferido en la tabla de marcadores comprueba la versión terminal. Dos escrituras sucesivas en la misma transacción conservaron dos marcadores y solo la última acreditó su efecto. Si un flush posterior sustituye la versión física antes del commit, la regla se abstiene aunque el valor observado no haya cambiado. La consulta contrasta la versión actual mediante otro snapshot. Confirmó una escritura, siguió leyendo su atribución histórica tras una escritura posterior y dejó la continuidad actual sin verificar. Se probó también una reescritura física de la tabla sintética. La firma de versión incluye el fichero de relación, `xmin` y `ctid`, y se limita a ese entorno. Al restaurar una base hay que rotar la época del operador antes de comprobar continuidad. La restauración completa no se ejecutó en este ensayo.

La interfaz JSON-2 de `odoograph.causal.store` devuelve ejecuciones recientes, etapas de operaciones visibles, efectos y referencias. La identidad de ejecución permite buscar, mientras el grupo lector, el actor, la compañía, la regla vigente del registro y los permisos de campo deciden la lectura. El ensayo autenticado también verificó el rechazo a un segundo usuario. Cada entrada HTTP lleva una ejecución propia y, cuando existe, la sesión nativa como vínculo. La consulta todavía no agrupa todos los callbacks y reanudaciones en un único turno cuando la sesión ha procesado varios. Los identificadores y metadatos de captura se conservan en el laboratorio. Los argumentos, valores, instrucciones, firmas de callback y claves quedan fuera del diario.

## Resiliencia

| Fallo controlado | Resultado del testigo independiente |
|---|---|
| Salida abrupta tras el origen, antes del intento | Sobrevivió el origen. Persistencia desconocida |
| Salida abrupta tras el intento | Sobrevivió el intento. Persistencia desconocida |
| Salida abrupta tras insertar el marcador y antes del commit | Sobrevivió la preparación del diario. PostgreSQL abortó la escritura y descartó el marcador |
| Salida abrupta tras el commit y antes del resultado de ejecución | Sobrevivieron la escritura y el marcador. Resultado de ejecución desconocido |
| Bloqueo de la tabla del diario | La escritura empresarial confirmó, con un marcador aislado, cero eventos de diario y cinco fallos contabilizados. Atribución desconocida |
| Interrupción simulada de la conexión del observador | Una anotación pasó por el fichero local y se reconcilió sin entradas duplicadas |
| Reinicio abrupto de PostgreSQL aislado | Dos entradas de diario, un marcador, cero duplicados; la escritura confirmada sobrevivió y la pendiente quedó revertida |

Las cuatro salidas usaron procesos desechables de Odoo que ejecutaron ORM real. Falta repetir esos puntos de caída en workers HTTP durante tráfico concurrente. El bloqueo del diario representa contención de su tabla. Quedan pendientes el agotamiento sostenido de conexiones, la prueba de disco lleno y un fallo simultáneo de PostgreSQL y del fichero local. Si el proceso cae antes de registrar el origen, solo un testigo independiente permite detectar ese hueco. Los contadores representan errores observados, con cobertura parcial sobre pérdidas reales.

## Carga MCP

Dos pares de calentamiento por intensidad y 16 pares medidos, en orden alternado. Cada solicitud del lote escribió en un pedido distinto. El p99 en estas muestras es descriptivo. El muestreo de conexiones activas incluyó otros procesos de la misma base y el WAL es el diferencial del clúster durante los lotes.

| Peticiones concurrentes | n por condición | p50 sin/con | p95 sin/con | p99 sin/con | WAL sin/con | Pico de conexiones activas |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 16 | 84,13 / 99,23 ms | 121,09 / 142,63 ms | 126,56 / 181,66 ms | 16.000 / 142.224 B | 3 |
| 2 | 32 | 105,51 / 133,67 ms | 175,62 / 223,79 ms | 209,47 / 252,95 ms | 9.840 / 253.112 B | 5 |
| 4 | 64 | 128,92 / 153,04 ms | 210,47 / 272,32 ms | 222,16 / 295,96 ms | 27.208 / 540.024 B | 5 |

Las 126 escrituras instrumentadas con calentamiento conservaron sus 126 orígenes y marcadores previstos con versión terminal verificada. El testigo SQL verificó el valor de cada petición en ambos brazos. Crecieron las relaciones de diario y marcadores 966.656 B en el conjunto de lotes, incluidos 155.648 B de índices. Las pruebas comparan una variante con flushes adicionales y varias confirmaciones independientes por solicitud. La cola de latencia y el WAL desaconsejan activar esta variante como opción general sin otra ronda de diseño y ensayos.

## Reproducir

- **Odoo.** Instalar `addons/odoograph_causal_lab` en `inv00_lab` mediante el despliegue local del workspace. Copiar `tools/probe_inv00_causal.py`, `tools/probe_inv00_causal_failures.py` y `tools/probe_inv00_vertical_live.py` a un mismo directorio privado del contenedor. En el shell de Odoo, ejecutar cada sonda con `runpy.run_path(ruta, init_globals={"env": env})`. Las sondas son secuenciales y limpian sus fixtures y la configuración.
- **PostgreSQL desechable.** Ejecutar `python tools/probe_inv00_causal_postgres.py` en el repositorio. Usa un contenedor sin red ni puertos publicados y elimina su volumen temporal al terminar.
- **Consulta.** El operador configura `odoograph.causal.epoch` y `odoograph.causal.policy` para el ensayo. La política contiene `enabled`, `actors`, `crons` y `targets`, con `ids` y `fields` por modelo. Un usuario del grupo lector configura una clave RPC propia en `ODOOGRAPH_LIVE_TOKEN` y consulta con `python tools/run_inv00_vertical.py --live-url http://localhost:8070 --list`. Con la misma conexión se puede usar `--show <ejecución>` o `--resolve <referencia>`.
- **Conservación.** `odoograph.causal.retention_days` configura entre 1 y 30 días, con 7 por defecto. El cron diario conserva el criterio de caducidad y reintenta las anotaciones locales de pérdida.

Explorer v0.1 puede apoyarse en esta proyección para el alcance validado. La reserva confirmatoria y las restricciones de publicación de capturas siguen cerradas. El alojamiento evaluado es Docker local.
