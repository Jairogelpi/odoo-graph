# INV-00.04 · Arquitectura dinámica

El [grafo de ejecución](execution-graph.json) reúne **11 recorridos, 81 pasos y
72 relaciones**. Cada paso identifica el punto nativo de Odoo, el orden
lógico, la observación y su evidencia. `followed_by` conserva la secuencia
de cada caso y `same_tool_call` enlaza la vista previa y la invocación
confirmada de la misma herramienta. Estas observaciones también aportan
evidencia al [grafo de arquitectura semántica](../semantic/README.md).

**Ejecución:** 2026-12-10, Odoo Enterprise `20.0+e-20261202` en Docker local.
**Resultado del chat:** una escritura autorizada y una denegación tras retirar
el permiso durante la confirmación. El estado de la base se comprobó en ambos casos.

El escenario principal fue un chat nativo con un usuario interno, una
compañía de ensayo, un adjunto sintético, una habilidad previamente cargada
y la herramienta nativa `ai_tool_update_records`. El efecto solicitado fue
cambiar el nombre de una categoría de contacto sintética. Se verificó
el flujo nativo de Odoo con respuestas simuladas del modelo. La búsqueda
vectorial usó un vector sintético y la consulta nativa contra PostgreSQL.
[Traza de los dos casos](native-turn.json)

## Del mensaje al efecto

| Paso | Punto de Odoo | Evidencia |
|---|---|---|
| 1. Disparo | `discuss.channel.message_post` persiste el mensaje. La entrada HTTP es `/ai/start_session_advance`; el rastro en shell llama a `_submit_agent_request` con las partes del mensaje ya almacenado. | Se registró el mensaje de usuario. La sesión pasó de `ready` a `waiting_model` con el usuario y la compañía del solicitante. |
| 2. Contexto y catálogo | `ai.agent._build_rag_context` consulta `ai.embedding`. `ai.session` construye la petición con historial, instrucciones y herramientas de la sesión. | El fragmento del adjunto y su identificador de fuente aparecieron en la petición, junto al catálogo de la herramienta de escritura. El vector del documento se precargó. |
| 3. Selección y vista previa | El callback restaura el entorno con `_get_completion_env`. `_process_completion_result` guarda la llamada del modelo y el despacho invoca `ir.actions.server._ai_tool_run`. | Se registró `ai_tool_update_records` con ID de llamada 1 y `confirmed=false`. La sesión pasó a `waiting_confirmation`. La vista previa mostró el valor solicitado y el dato empresarial conservó el original. |
| 4. Aprobación | `/ai/resume_pending_interaction` reanuda el lote. El rastro en shell invoca el método subyacente con `confirm_once`. | La misma llamada pasó por el despachador con `confirmed=true`. La ficha técnica de la acción se ejecutó en `sudo`, y el intento de escritura del registro de negocio conservó la identidad del solicitante con `sudo=false`. |
| 5. Efecto o denegación | `res.partner.category.write` aplica los permisos efectivos del ORM. `ai.session.event` guarda el resultado de herramienta con el mismo ID de llamada. | Con permiso, se observó exactamente una escritura. Tras retirar el grupo entre la vista previa y la confirmación, el ORM lanzó `AccessError`, Odoo registró `success=false` y el registro conservó su valor. |
| 6. Cierre | La sesión vuelve a pedir una respuesta y `_finish_exchange` publica el mensaje final. La prueba consulta directamente PostgreSQL. | Ambos casos volvieron a `ready` y publicaron un mensaje final. La consulta SQL confirmó valores distintos según el resultado real de la herramienta. |

| Caso | Nombre inicial y durante la vista previa | Nombre después de confirmar, comprobado por SQL | Resultado de herramienta |
|---|---|---|---|
| Permiso vigente | `INV00 dynamic original` | `INV00 dynamic verified` | `success=true`, una escritura |
| Permiso revocado después de la vista previa | `INV00 dynamic original` | `INV00 dynamic original` | `success=false`, `AccessError`, cero escrituras completadas |

La secuencia registrada fue `ready → waiting_model → waiting_confirmation →
waiting_model → ready` en los dos casos. El estado de sesión `ready`
confirma que el ciclo se cerró. El resultado de la herramienta y la consulta
SQL permiten determinar por separado si la tarea produjo el efecto solicitado.

## Evidencia HTTP y límites

Sobre `inv00_dynamic_http_20261210`, una base nueva de laboratorio separada,
pasaron las dos pruebas nativas `TestAiToolUpdateRecords.test_update_records_tool`
y `TestAiToolUpdateRecords.test_update_records_tool_access`. El log registró
cuatro peticiones HTTP de inicio de sesión agéntica, diez callbacks
simulados y una petición de reanudación. El resumen fue **2 pruebas,
0 fallos, 0 errores**. El log está en
`/tmp/inv00_dynamic_http_20261210.native.log` dentro de `odoo20_app`.
Estas pruebas HTTP y el rastro detallado en shell son ejecuciones complementarias.

La ejecución de shell se realizó en `inv00_routes_20261210` y revirtió las
transacciones después de comprobar el efecto. Una consulta posterior
encontró cero usuarios, categorías o fuentes de este ensayo. El rastro
verifica recuperación desde un vector precargado y una habilidad ya cargada.
El estado de la fuente quedó en `processing`, por lo que este ensayo no
verifica el proceso de indexación ni la carga de habilidades desde un chat
nuevo. Hubo cero llamadas al transporte de inferencia. La selección real
del modelo, el consumo y el coste siguen siendo parte de U1.

## Automatizaciones

Las [tres trazas de automatización](automation-turns.json) se ejecutaron
en `inv00_routes_20261210` con datos sintéticos y respuestas simuladas.
En los dos casos de escritura autorizada, la automatización abrió su canal
y su sesión con el solicitante y la compañía correctos. La primera llamada
cargó la habilidad mediante `ai_tool_load_skills`; la segunda tomó la
herramienta `ai_tool_update_records` de ese catálogo. Odoo aplicó
`auto_confirm=True`, ejecutó la escritura del nombre de la categoría como
el solicitante y sin `sudo` sobre el registro, y cerró la sesión. La lectura
SQL comprobó el valor y cada caso se revirtió.

| Recorrido | Evidencia verificada |
|---|---|
| Regla por cambio de registro | La escritura de un campo vigilado en un contacto activó la regla `base.automation` y su acción de tipo IA. La herramienta cambió la categoría sintética a `INV00.04 verified`. |
| Revocación de compañía después del disparo | Tras la escritura inicial del contacto se retiró al usuario el acceso a la compañía de la sesión. Odoo rechazó el primer callback con `AccessError` antes de despachar una herramienta. La categoría conservó `INV00.04 original`. |
| Regla programada | Se llamó al cuerpo nativo del trabajo de cron sobre un disparador vencido. Odoo actualizó `last_run` y adelantó la próxima ejecución. El turno produjo el mismo cambio verificado por SQL. El ensayo interceptó el commit del trabajo para revertir los datos. |

El caso programado de esa tabla ejercita el cuerpo del trabajo en una
transacción de laboratorio. Una consulta posterior confirmó el rollback de
usuarios, categorías y reglas de esos ensayos.

### Worker real de cron

En `inv00_worker_20261210` arrancó un **`WorkerCron` de Odoo** para una
regla vencida. El mismo PID registró el inicio y la finalización del trabajo.
El worker ejecutó el cuerpo del cron, adelantó el próximo disparo, abrió la
sesión del agente y usó el transporte JSON-RPC nativo con un proveedor
simulado en loopback. La sesión guardó el ID del cron y el usuario de la
tarea. `ai_tool_load_skills` habilitó `ai_tool_update_records`, que completó
la escritura con el mismo usuario. Una conexión posterior leyó
`INV00 worker verified` de PostgreSQL, con el valor ya confirmado.
[Evidencia del worker](worker-cron.json) · [Intercambios con el simulador](worker-transport.json)

La petición conservó el contexto de autoconfirmación durante el turno. Al
cerrarlo, la sesión quedó en `ready` y Odoo desactivó `auto_confirm`. Después
se desactivaron la regla y el trabajo y se retiró la configuración temporal
del simulador. La base aislada conserva el resultado sintético para auditoría.

## Acción IA síncrona y campo IA

| Recorrido | Evidencia actual |
|---|---|
| Acción IA síncrona | `ir.actions.server.run` llamó al flujo directo. Odoo ejecutó la herramienta de prueba una vez y el registro cambió de `INV00 synchronous initial` a `INV00 synchronous verified`. La traza carece de ID de agente y de sesión persistida. |
| Campo IA | `_fill_ai_field` pidió una respuesta estructurada, asignó el valor y el ORM escribió el campo sintético `x_inv00_dynamic_ai_field`. SQL devolvió `INV00 AI field verified`. No hubo despacho por `_ai_tool_run` ni sesión persistida. |

Cada caso se comprobó por SQL antes de revertir la transacción. Los resultados
coinciden con el ensayo histórico L0.1.
[Trazas directas](direct-paths.json)

## Inferencia nativa con IAP real

El preflight histórico encontró cero créditos en las dos bases consultadas.
Después, la cuenta de Odoo AI de `inv00_lab` mostró 10.0 créditos y se ejecutó
un ensayo sintético con el transporte nativo: embeddings reales de documento
y consulta, recuperación del fragmento esperado, selección remota de
`ai_tool_get_fields` y respuesta final con cita. La primera consulta ORM
posterior fue 9.9951. Un intento stateful adicional con fuente y registro
sintéticos terminó en `ready`, sin alcanzar `waiting_confirmation` ni escribir;
su lectura posterior fue 9.8728. La consulta ORM de E30 devolvió 9.869.
[Traza IAP de lectura](iap-native-turn.json) · [preflight](iap-preflight.json).

En E31, IAP seleccionó `ai_tool_update_records` en la sesión persistida.
Odoo generó la vista previa y esperó confirmación. La categoría conservaba
el nombre original según otra conexión PostgreSQL. Tras `confirm_once`,
la herramienta devolvió éxito y la consulta independiente confirmó el valor
nuevo y el autor de la escritura. Una segunda ronda IAP publicó la respuesta
final. El saldo bajó de 9.869 a 9.8626 durante el intervalo. La prueba invocó
los métodos nativos desde Shell con el transporte síncrono. La prueba HTTP
previa cubre la ruta de confirmación por navegador con transporte simulado.
[Traza E31](iap-confirmed-turn.json).

Para repetir E31 en un laboratorio, crear un solicitante interno con permiso
para la categoría sintética y un agente con la herramienta de actualización
cargada. Mantener `auto_confirm` desactivado y usar el transporte nativo
síncrono para completar las rondas sin un webhook público. Iniciar el turno,
confirmar la transacción y verificar `waiting_confirmation` y el valor original
desde otra conexión. Autorizar solo la llamada que propone el modelo, ID,
campo y valor sintéticos esperados. Reanudar con `confirm_once`, confirmar la
transacción y consultar el valor y `write_uid` desde otra conexión antes de
limpiar el ensayo. La prueba E31 restauró el webhook después de comprobar el
resultado. Consultar el saldo por ORM antes y después.

El build Odoo.sh en el build de referencia sí se abrió por SSH y ORM. Su cuenta nativa de
odoo_ai devolvió 0 créditos, por lo que allí no se inició inferencia. La base
local inv00_lab y el build Odoo.sh tienen saldos independientes. No se compraron
créditos. [Comprobación de alojamiento](iap-preflight.json).

## Rutas adicionales

El grafo también incorpora [MCP autenticado](../quickstart.md#7-verificar-oauth-mediante-descubrimiento),
la [confirmación delegada a un subagente y el callback de Live Chat con invitado](../quickstart.md#9-verificar-identidad-y-permisos-locales).
[verified-paths.json](verified-paths.json) contiene la transcripción resumida
de esas observaciones y sus referencias. Cada caso conserva el contexto de su
prueba. En MCP se verificó una lectura de metadatos con el usuario del token y
sin sesión nativa de chat. En Live Chat se verificó la restauración de la
identidad del invitado y el canal de notificación con el manejador de
herramientas simulado por la prueba nativa.

## Consultar el grafo

```powershell
$graph = 'specs/001-mapa-agentes-odoo/dynamic/execution_graph.py'
python $graph summary
python $graph case chat/permission_revoked
python $graph case automation/schedule_confirmed
python $graph case automation/worker_cron_confirmed
python $graph case direct/synchronous_server_action
python $graph case direct/ai_field
python $graph case mcp/oauth_read
```

La validación comprobó que todos los recorridos son continuos, que las
relaciones referencian pasos existentes y que los efectos y denegaciones
coinciden con las trazas de origen.

## Reproducir

Las bases `inv00_routes_20261210` y `inv00_worker_20261210` de las trazas
son históricas y ya no están en Docker. Los JSON y el grafo conservan sus
resultados. Para repetir el chat y las automatizaciones, preparar un
laboratorio aislado con los módulos indicados en el
[procedimiento de pruebas nativas](../quickstart.md#9-verificar-identidad-y-permisos-locales).
Los ejemplos suponen que ese laboratorio se llama `inv00_routes_20261210`.
El [guion de observación](trace_native_turn.py) actúa dentro de Odoo Shell.

```powershell
$dir = 'specs/001-mapa-agentes-odoo/dynamic'
$out = Get-Content -Raw -Encoding utf8 "$dir/trace_native_turn.py" |
  docker exec -i odoo20_app python3 /opt/odoo/setup/odoo shell -c /etc/odoo/odoo.conf -d inv00_routes_20261210 --no-http --log-level=error
if ($LASTEXITCODE -ne 0) { throw 'Falló la traza nativa' }
$evidence = @($out | Where-Object { $_ -like 'INV00_DYNAMIC_JSON=*' })
if ($evidence.Count -ne 1) { throw 'Falta la evidencia dinámica' }
$evidence[0].Substring('INV00_DYNAMIC_JSON='.Length) |
  ConvertFrom-Json | ConvertTo-Json -Depth 20 | Set-Content -Encoding utf8 "$dir/native-turn.json"
```

Para repetir los tres casos de automatización y regenerar el grafo:

```powershell
$out = Get-Content -Raw -Encoding utf8 "$dir/trace_automation.py" |
  docker exec -i odoo20_app python3 /opt/odoo/setup/odoo shell -c /etc/odoo/odoo.conf -d inv00_routes_20261210 --no-http --log-level=error
if ($LASTEXITCODE -ne 0) { throw 'Falló la traza de automatización' }
$result = @($out | Where-Object { $_ -like 'INV00_AUTOMATION_JSON=*' })
if ($result.Count -ne 1) { throw 'Falta la evidencia de automatización' }
$result[0].Substring('INV00_AUTOMATION_JSON='.Length) |
  ConvertFrom-Json | ConvertTo-Json -Depth 20 | Set-Content -Encoding utf8 "$dir/automation-turns.json"
python "$dir/execution_graph.py" build
```

Para repetir las pruebas nativas HTTP, usar otra base nueva y el puerto
de pruebas interno del contenedor.

```powershell
$tags = '/ai:TestAiToolUpdateRecords.test_update_records_tool,/ai:TestAiToolUpdateRecords.test_update_records_tool_access'
docker exec odoo20_app python3 /opt/odoo/setup/odoo -c /etc/odoo/odoo.conf `
  -d inv00_dynamic_http_fresh --db-filter=^inv00_dynamic_http_fresh$ --http-interface=127.0.0.1 `
  --http-port=18082 --workers=0 --max-cron-threads=0 --without-demo=all `
  -i ai --test-tags $tags --stop-after-init
```

### Worker y rutas directas

Usar una base aislada nueva llamada `inv00_worker_20261210`, con los addons
nativos `ai`, `ai_agentic` y `ai_fields`. [Preparar la prueba](prepare_worker_fixture.py)
devuelve el ID de la habilidad y deja la regla desactivada. Copiar
[el simulador](worker_mock_provider.py) al contenedor y arrancarlo en loopback
con ese ID. Arrancar un proceso Odoo con una sola base, HTTP desactivado,
`--workers=1` y `--max-cron-threads=1`. Desde Odoo Shell ejecutar
[la activación de la regla](arm_worker_fixture.py).

Una vez que el log del worker registre el fin del trabajo, ejecutar
[las dos rutas directas](trace_direct_paths.py). Por último,
[verificar el efecto del worker y desactivar la regla](verify_worker_effect.py).
Guardar el resultado junto con las líneas de inicio y finalización del
worker y las respuestas del simulador. Terminar los procesos de ensayo.
