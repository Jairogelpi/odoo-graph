# INV-00.05 · Contexto e inteligencia

**Referencia** Odoo Enterprise `20.0+e-20261202`, Docker local, `inv00_lab`, 10 de diciembre de 2026. Evidencia mediante código, SQL y ensayos sintéticos. E27 verifica embeddings, recuperación y lectura por IAP real. E31 verifica selección de herramienta, confirmación y escritura con texto sintético en el mensaje. [Comprobación y límites](../dynamic/iap-preflight.json).

## Mapa del contexto

Las rutas de código son relativas a `/opt/odoo/odoo/addons` en `odoo20_app`.

| Entrada o capa | Información y transformación | Destino, persistencia y evidencia |
|---|---|---|
| Instrucciones del agente | Protocolo global, prompt del agente, configuración del canal, protocolo de fuentes, catálogo de habilidades y detalles de las habilidades cargadas. Las herramientas se envían como nombre, instrucciones y esquema. | Payload de cada ronda. `ai/models/ai_agent.py:392`, `ai/models/ai_session.py:655,1421,1447`. Código y catálogo observado en la traza del worker. |
| Chat y disparador de agente | Historial de eventos, mensaje nuevo, herramientas y sus resultados. Se añade fecha UTC, identidad, compañías activas, vista actual si existe, registro vinculado, agente, estado de confirmación y RAG. El núcleo pide el historial sin pasar un límite a `_get_history`. | `ai.session.event.metadata` contiene mensajes y resultados de herramientas. El contexto efímero se incorpora al payload de cada ronda sin crear otro evento de historial, pero el payload y el RAG de la interacción pueden persistir en `ai.session.request_payload` y `state`. `ai/models/ai_session.py:457,480,551,655,1056`. [Traza nativa](../dynamic/native-turn.json) · [Worker](../dynamic/worker-transport.json). |
| Registro vinculado y entorno | Antes de serializar el registro, el núcleo comprueba lectura sin sudo. La serialización omite binarios, campos cuyo acceso se deniega y relaciones múltiples de más de 50 elementos. El snapshot de ejecución filtra las compañías accesibles y el callback restaura usuario e invitado y comprueba cambios de acceso a compañía. | Contexto de registro para el modelo y contexto de ejecución para el callback. `ai/models/ai_session.py:262,502,516,524,1056` y `ai/models/models.py:31`. [Pruebas de revocación](../dynamic/native-turn.json). |
| Acción IA síncrona y campo IA | Reciben un prompt y los campos que solicita la operación mediante `_get_ai_context` y `_ai_read`. La acción añade fecha, modelo, registro y, cuando proceden, partes de archivo. El campo usa un esquema de salida. | La vía directa recompone sus mensajes y resultados en memoria durante la llamada. En las pruebas se verificaron las escrituras sin crear una sesión persistente. `ai/models/ir_actions_server.py:208,269`, `ai/models/models.py:88,187`, `ai/utils/ai_fields_tools.py:165` y `ai/models/ai_session.py:1283`. [Trazas directas](../dynamic/direct-paths.json). |
| Respuesta puntual de agente | `_generate_single_response` construye instrucciones y herramientas del agente y puede anteponer RAG al texto del usuario. Lo utilizan, entre otros, el compositor, las plantillas con prompts IA y los resúmenes de transcripción. | Flujo directo, sin el historial persistente de chat. `ai/models/ai_agent.py:283,358` y `ai/controllers/ai.py`. Evidencia estática para estas superficies. |
| Subagente y Live Chat | La sesión hija ejecuta su propio turno y entrega al padre su estado, contenido y posibles adjuntos como resultado de herramienta. Live Chat usa el usuario público con el invitado original restaurado en el callback. | El resultado del hijo se incorpora al turno del padre. `ai/models/ai_session.py:516,773,1028`. [Pruebas de delegación e invitado](../dynamic/verified-paths.json). La prueba de invitado no acredita acceso a cada tipo de fuente. |
| Artefactos y extensiones | `ai_artifact`, instalado, puede sustituir partes del historial por referencias e incorporar artefactos activos en las rondas del turno y exponer una herramienta para recuperar contenido. `ai_account_reports`, también instalado, extiende el contexto del canal de informes. `ai_website` y `ai_marketing_automation` declaran extensiones, pero estaban desinstalados en la base. | Superficies internas de enriquecimiento. `ai_artifact/models/ai_session.py:31`, `ai_account_reports/models/ai_session.py:24`, `ai_website/models/ai_session.py:23,72` y `ai_marketing_automation/models/ai_session.py:11`. Evidencia estática y estado de módulos consultado. |
| MCP | El cliente externo decide qué contexto añade, qué modelo usa y cómo conserva sus mensajes. Envía argumentos y recoge salidas de las herramientas bajo la identidad del token. | En la lectura verificada, Odoo devuelve datos al cliente sin pasar por su bucle de inferencia. `ai_mcp/models/ai_mcp_request_dispatcher.py`. [Lectura por OAuth](../quickstart.md#7-verificar-oauth-mediante-descubrimiento) · [Documentación de MCP](https://www.odoo.com/documentation/20.0/applications/productivity/ai/mcp_server.html). |

### Contexto inicial y multimodal

El contexto inicial del compositor se guarda como evento de usuario cuando se abre el chat. Según la interfaz, puede contener el chatter del registro, la selección y el texto completo del editor, el contenido del visor de archivos o una imagen de referencia. El addon instalado `ai_product` puede añadir la imagen y las descripciones del producto. `ai_social` puede añadir datos aún sin guardar del formulario y `ai_website` el catálogo de bloques HTML. Estos dos estaban desinstalados. `ai/models/ai_agent.py:168-192`, `ai/models/ai_composer.py:91` y los respectivos `models/ai_composer.py`.

La exclusión de binarios al serializar un registro vinculado solo se aplica a esa representación. La lectura explícita de adjuntos usa `inline_data` para PDF e imágenes y puede incluir el texto indexado de otros archivos. En esa lectura se reutilizan referencias por checksum, puede reducirse un PDF a páginas del inicio y del final si la ruta fija un límite y puede truncarse el texto si el llamador activa esa opción. `ai/models/ir_attachment.py:78-179`. En consecuencia, conviene medir las partes de archivo por separado del texto.

## Recuperación de conocimiento

| Etapa | Flujo y comprobación |
|---|---|
| Preparar fuentes | El núcleo vincula adjuntos y URLs a `ai.agent.source`. Los adjuntos tabulares se dividen por filas y las demás fuentes usan el fragmentador o la extracción específica. Para URLs, `ai.web.scraper.batch` envía las URLs y la URL de base al servicio de extracción, consulta el lote y entrega el contenido a `ai.web.page` antes de indexar. `ai/models/ir_attachment.py:215`, `ai/models/ai_web_page.py:110,136` y `ai/models/ai_web_scraper_batch.py:196`. Evidencia estática. |
| Indexar | `ai.embedding` guarda texto, modelo y registro de origen, modelo de embedding y vector de 1.536 dimensiones. El cron agrupa por modelo y envía títulos y fragmentos en modo `document`. El constructor de lotes usa 100 entradas y 10.000 tokens estimados como umbrales, con la aproximación de un token por cuatro caracteres. Ante falta de crédito marca los registros afectados con `iap_credit_error`. La generación puede reutilizar embeddings de duplicados y la reindexación reconstruye fragmentos. `ai/models/ai_embedding.py:21,114,138,233,243`, `ai/models/ai_embedding_mixin.py:104,155,174`. En PostgreSQL se confirmó pgvector 0.8.7 y el índice HNSW con distancia coseno. |
| Recuperar | Con texto y fuentes configuradas, la primera ronda obtiene el vector de la consulta en modo `query`. Busca hasta cinco coincidencias por similitud coseno, filtradas por destinos activos, modelo de embedding y vector disponible. El SQL no fija un umbral de similitud. El bloque RAG se conserva en el estado para las rondas siguientes del turno. Sin fuentes activas, sin coincidencias o ante falta de crédito en el embedding de consulta, puede continuar sin RAG. `ai/models/ai_agent.py:209`, `ai/models/ai_embedding.py:43,273`, `ai/models/ai_session.py:655`. En los dos casos de la traza, el SQL de búsqueda nativo incorporó el fragmento al payload con un vector sintético y una respuesta de embedding simulada por caso. [Traza](../dynamic/native-turn.json) · [Procedimiento original](../dynamic/trace_native_turn.py). |
| Citar y autorizar | Los fragmentos se marcan con el ID de la fuente. La salida formatea las citas que corresponden al agente y cuya fuente pasa `user_has_access`. Es un control de presentación distinto de seleccionar contexto antes del envío. La opción de limitarse a fuentes agrega una instrucción al prompt. `ai/models/ai_agent.py:209,253,392` y `ai/models/ai_agent_source.py:192`. El uso de una cita visible por sí solo no acredita ni la política de recuperación ni que la fuente sustente cada afirmación. |
| Conectores opcionales | `ai_documents_source` y `ai_knowledge` extienden los destinos y los controles de acceso a Documentos y Artículos respectivamente. `ai_agentic_documents` y `ai_agentic_knowledge` añaden capacidades de herramientas. Los cuatro estaban desinstalados en `inv00_lab`. La revisión estática identifica el contrato, y la recuperación y las citas con acceso revocado en esos conectores quedan sin ensayo. [Inventario](../inventory/README.md) · [Agentes y fuentes](https://www.odoo.com/documentation/master/applications/productivity/ai/agents.html). |
| Web bajo demanda | `_ai_tool_web_search` envía la consulta y una pista opcional a una inferencia directa con `web_grounding=True`, sin herramientas en esa llamada. El resultado y las referencias vuelven al agente como salida de herramienta. Esta operación es independiente del índice de URLs y puede añadir una inferencia dentro de otra. `ai/models/ai_tool.py:1208`. Evidencia estática. |
| Búsqueda de documentos similares en Helpdesk | `ai_helpdesk` indexa el título, descripción y mensajes de tickets cuando corresponde al equipo. Su compositor puede añadir hasta 20 tickets similares a la apertura del chat mediante `_get_similar_documents`, una recuperación documental distinta de los cinco fragmentos del agente. `ai_helpdesk/models/helpdesk_ticket.py:93-144`, `ai_helpdesk/models/ai_composer.py:7` y `ai/models/ai_embedding.py:74`. Código disponible, addon desinstalado en la base. |

## Llamadas y costes observables

| Operación | Contrato y medición |
|---|---|
| Chat, subagentes, automatización y título | La sesión guarda UUID técnico, número de ronda y payload, y envía después del commit. `1/get_completions` usa callback. Con webhook desactivado se usa `1/get_completions_sync`. El límite inicial por defecto es 30 rondas de sesión y el agente puede pedir permiso para continuar. El título puede emitir una llamada separada con `usage=channel_name`. `ai/models/ai_session.py:551,655,998` y `ai/controllers/thread.py:109`. |
| Acción, campo y operaciones directas | `1/get_completions_sync`. El bucle directo también puede volver al modelo después de una herramienta y tiene su propio límite por ejecución. Las etiquetas observadas incluyen `agent:custom`, `ai_action` y `ai_field`. `ai/models/ai_session.py:1283,1338,1397`. |
| Embeddings, web y voz | Indexar documentos y vectorizar la consulta usan `1/get_embeddings` con modos distintos. La búsqueda web puede generar una llamada anidada con `usage=web_search`. La transcripción dispone de rutas propias para audio y para abrir y reportar el uso de una sesión en tiempo real. Ese reporte de voz no demuestra medición equivalente de las completions del agente. `ai/models/ai_embedding.py:273`, `ai/models/ai_tool.py:1208` y `ai/controllers/ai.py:55-108`. |
| Descubrimiento del modelo de embeddings | El núcleo consulta rutas separadas para descubrir el modelo por defecto y los modelos disponibles (`1/get_default_embedding_model` y `1/get_supported_embedding_models`). Estas llamadas salen por el transporte sin añadir token IAP. Su existencia no demuestra un cargo. `ai/models/ai_embedding.py:222-231`. |
| Generación de imágenes | La herramienta reúne el prompt y las referencias de imagen, usa una completion directa con `image_generation=True` y materializa los resultados binarios como adjuntos. Puede añadir una llamada al turno que la invoca. `ai/models/ai_tool.py:1147-1206`. Evidencia estática. |
| Otras llamadas opcionales | Website añade generación de texto de página y completions de revisión y refinamiento, con un reintento previsto para salidas que no se pueden interpretar. ESG envía datos para generar métricas en un resultado estructurado con `usage=esg_metrics`. VoIP puede encadenar la transcripción del artefacto con un resumen de agente. `ai_website/models/website_page.py:116`, `ai_website/models/ai_tool.py:357`, `ai_website/models/ai_website_service_refinement.py:469`, `ai_esg/wizard/metrics_ai_generation_wizard.py:263`, `ai/models/mail_call_artifact.py:138` y `voip_ai/models/voip_call.py:124`. Los tres addons opcionales estaban desinstalados. |
| Frontera IAP | `call_odoo_ai_transport` envía al endpoint de Odoo AI, con token de cuenta y UUID de base cuando corresponde. El contrato local de completion consume `result`, y los mensajes pueden contener metadatos del proveedor para reanudar el diálogo. `usage` es una etiqueta funcional. En las cuatro tablas inspeccionadas no hay columnas específicas de tokens, créditos, uso o precio. El saldo se obtiene del servicio IAP mediante `iap.account.get_credits`; es una medida agregada. `ai/utils/ai_utils.py:71,92,109`, `ai/utils/types.py:43,52,79`, `ai/models/ai_session.py:524` e `iap/models/iap_account.py:365`. [Documentación de proveedores Odoo AI](https://www.odoo.com/documentation/20.0/applications/productivity/ai.html) · [Catálogo y consumo de créditos](https://iap.odoo.com/iap/in-app-services/867). |

En el simulador de loopback, el worker cron hizo **3 solicitudes de completion** para cargar una habilidad, ejecutar una herramienta y sintetizar la respuesta. La acción síncrona hizo **2** y el campo IA **1**. Son solicitudes registradas de esos casos, sin consumo IAP atribuible. Odoo indica que el consumo depende de la función, la complejidad y el tamaño de la petición. El número de rondas sirve para comparar cargas dentro del laboratorio, pero no permite convertirlas en créditos ni en euros por turno. [Traza de transporte](../dynamic/worker-transport.json) · [Catálogo IAP](https://iap.odoo.com/iap/in-app-services/867).

### Alcance de la auditoría de addons

La revisión buscó llamadores del transporte y del bucle de inferencia, consultas de similitud y extensiones de sesión y compositor en el árbol de addons nativos. También buscó llamadores de inferencia en `/mnt/extra-addons`. Ahí encontró el instrumento de laboratorio `inv00_lab`, instalado, y `ai_version_control`, con evaluaciones y transferencias que llaman a la vía directa y sin entrada en el catálogo de la base al consultar. Son capas locales identificadas aparte del núcleo. La búsqueda cubre referencias explícitas y complementa el inventario estático, que sigue siendo la referencia para herramientas y modelos de negocio que aportan datos por configuración. [Inventario y alcance](../inventory/README.md).

## Oportunidades de optimización

| Prioridad | Oportunidad respaldada por el mapa | Cómo medirla |
|---|---|---|
| 1 | Acotar los campos, partes de archivo y resultados de herramientas al objetivo. Elegir campos en el snapshot de acciones y evitar respuestas de herramienta excesivas reduce los datos que pueden volver al modelo en cada ronda. | Bytes por bloque y por ronda, rondas hasta el efecto, exactitud y mismos permisos. Evaluar los cambios por separado para chat, acción y campo. |
| 2 | Mantener un corpus pertinente y actualizado. Revisar fragmentos repetidos y estados de indexación antes de reprocesar todo el corpus. El top 5 es un límite del código revisado. | Acierto entre los cinco fragmentos, proporción de citas válidas, recuperación vacía, errores de indexación y solicitudes de embedding por actualización. |
| 3 | Limitar el historial arrastrado iniciando otro hilo cuando cambie el objetivo y reservar web, subagentes y razonamiento prolongado para casos que lo requieran. Los tool results y los saltos a otros agentes pueden multiplicar el trabajo. | Solicitudes por salida válida, tamaño del historial reenviado, rondas padre e hijo, fallos y latencia. Mantener el resultado y la confirmación como criterios de comparación. |
| 4 | Si se retoma la medición IAP, aislar en un turno sintético las completions, embeddings de consulta e indexación, el título y otras llamadas auxiliares. | Medir saldo inicial y final de la misma cuenta, sin tráfico simultáneo, y correlacionar latencia, rondas, tipo de llamada y efectos. Si solo se dispone de saldo agregado, reportar el delta del ensayo. Tokens y coste por llamada requieren telemetría que el proveedor exponga. |

Para comparar cambios, repetir las mismas consultas y tareas con el mismo corpus, usuario, compañía y conjunto de herramientas. Usar consultas con un pasaje esperado y otras que deban quedar sin respuesta por falta de evidencia o permisos. Una reducción de bytes o rondas solo cuenta como mejora si se conservan la recuperación útil, las citas verificables y los efectos permitidos. Registrar la latencia por separado para recuperación local y llamadas externas cuando estas se midan.

## Evidencia actual reproducible

La consulta confirmó **3 agentes, 0 fuentes, 0 fragmentos, 0 vectores, 2 sesiones en estado `ready` sin payload y 0 eventos**. Por tanto, la base actual acredita el esquema y el estado del laboratorio. La inclusión del fragmento y los recuentos de inferencia proceden de las trazas históricas enlazadas. Esta consulta no lee contenido, identificadores de usuarios, prompts ni credenciales.

```powershell
@'
BEGIN READ ONLY;
SELECT name, state FROM ir_module_module
WHERE name IN ('ai', 'ai_artifact', 'ai_mcp', 'ai_fields', 'ai_server_actions',
  'ai_account_reports', 'ai_documents_source', 'ai_knowledge', 'ai_agentic_documents',
  'ai_agentic_knowledge', 'ai_livechat', 'ai_website', 'ai_marketing_automation')
ORDER BY name;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SELECT indexdef FROM pg_indexes WHERE tablename = 'ai_embedding' AND indexname LIKE '%vector%';
SELECT (SELECT count(*) FROM ai_agent) AS agents,
       (SELECT count(*) FROM ai_agent_source) AS sources,
       (SELECT count(*) FROM ai_embedding) AS chunks,
       (SELECT count(embedding_vector) FROM ai_embedding) AS vectors,
       (SELECT count(*) FROM ai_session_event) AS events;
SELECT loop_state, count(*) AS sessions, count(request_payload) AS payload_rows
FROM ai_session GROUP BY loop_state ORDER BY loop_state;
SELECT table_name, column_name FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name IN ('ai_session', 'ai_session_event', 'ai_embedding', 'iap_account')
  AND column_name ~ '(tokens|credits|usage|cost|price)'
ORDER BY table_name, column_name;
ROLLBACK;
'@ | docker exec -i odoo20_db psql -X -U admin -d inv00_lab -v ON_ERROR_STOP=1
```

El experimento siguiente mide la recuperación con embeddings generados localmente. La sección de IAP separa el ensayo real de embeddings, recuperación y selección remota de herramienta del intento stateful que no alcanzó confirmación. Las extensiones desinstaladas se describen a partir de sus contratos en esta compilación.

### Ensayo local de recuperación sin proveedor

Se ejecutó `ai.embedding._get_similar_chunks` dentro del shell de Odoo con una tabla temporal `ai_embedding` que solo existió en esa conexión. El escenario incluyó seis vectores elegibles y cuatro exclusiones de SQL: otro registro, otro modelo de embedding, vector nulo y otro modelo de origen. Se confirmó que devuelve los cinco mejores en orden y que sin destinos devuelve `None`. En el agente real sin fuentes, `_build_rag_context` devolvió `None` con `_get_embeddings` instrumentado para fallar si llegaba a invocarse. La transacción se revirtió y una conexión aparte confirmó que `public.ai_embedding` seguía con 0 filas. Este ensayo comprueba la consulta nativa y la salida sin fuentes. La relevancia de un corpus real, la ejecución del plan HNSW bajo volumen y tráfico representativos y la facturación se mantienen fuera del resultado.

| Medición del ensayo | Resultado |
|---|---|
| Vectores elegibles, ordenados por similitud | `1, 2, 3, 4, 5, 6` |
| Resultado nativo con límite por defecto | `1, 2, 3, 4, 5` |
| Otro registro, otro modelo de embedding, vector nulo u otro modelo de origen | IDs `7, 8, 9, 10` excluidos. Los candidatos 7, 8 y 10 habrían empatado en primer lugar sin sus filtros. |
| Sin destinos de recuperación o sin fuentes del agente | `None`. El caso sin fuentes no llamó al método de embedding. |

Para repetir el caso en `odoo shell`, usar una tabla temporal con las columnas `id, res_id, res_model, embedding_model, embedding_vector` y tipo `vector(1536)`. Pasar el vector de consulta `[1, 0, …]`, los destinos `{'ir.attachment': env['ir.attachment'].browse(1)}` y el modelo `test` a `_get_similar_chunks`. Usar los pares iniciales `(1,0), (4,1), (3,1), (2,1), (1,1), (1,2)` para los IDs 1–6, completando los vectores con ceros. Asignar el vector de consulta al ID 7 con `res_id=2`, al 8 con modelo `other` y al 10 con origen `ai.web.page`. Poner el vector del 9 a nulo. Revertir la transacción después de comprobar el resultado.

### Ensayo local con embeddings reales

Se usaron diez pasajes sintéticos de negocio y doce preguntas en español. Los pasajes se trataron como un corpus de prueba y sus respuestas esperadas se fijaron antes de ejecutar la inferencia. Se generaron vectores en CPU con el modelo ONNX cuantizado de `multilingual-e5-small`, revisión `47e7f55`, con prefijos `passage:` y `query:`, media enmascarada y normalización L2. Se añadieron ceros a las 384 dimensiones hasta llegar a las 1.536 de la columna Odoo, lo cual conserva el coseno. El método nativo `_get_similar_chunks` ordenó el corpus en PostgreSQL desde una tabla temporal. Para las doce consultas el orden de los cinco primeros coincidió con el cálculo independiente de similitud coseno. Los pasajes y consultas se procesaron localmente. [Modelo y pesos](https://huggingface.co/Xenova/multilingual-e5-small/blob/main/onnx/model_quantized.onnx) · [Datos del ensayo](retrieval-e5.md).

| Métrica | Resultado |
|---|---|
| Acierto de la fuente esperada en posición 1 | 10/10 preguntas respondibles |
| Recuperación de la fuente esperada entre las primeras 5 | 10/10 preguntas respondibles |
| Salida del recuperador ante consultas sin evidencia en el corpus | 2/2 devolvieron cinco candidatos, incluso con un primer resultado ajeno al tema |
| Similitud coseno del primer candidato | 0,84012–0,88108 en preguntas respondibles; 0,83039 y 0,81469 en las dos preguntas sin evidencia |

El resultado corresponde a un solo corpus pequeño y sintético y no estima el rendimiento del modelo de Odoo IAP. El método ordena candidatos, así que devolver cinco resultados no implica que exista evidencia. Las dos consultas negativas tampoco establecen un umbral generalizable. Si se compara un ajuste futuro, medir el acierto y el comportamiento sin evidencia con un conjunto independiente.

### Comprobación IAP con recuperación y selección remotas

En inv00_lab se ejecutaron embeddings nativos IAP de un documento y una
consulta, se vaciaron los cambios al vector store y el método de recuperación
nativo devolvió el fragmento sintético esperado. Después, una llamada real de
Odoo AI terminó con una selección del modelo remoto: ai_tool_get_fields para
res.currency con include_description=false. La herramienta devolvió 17 campos
y el texto final citó la fuente sintética. La traza completa, el aislamiento y
los resultados están en [iap-native-turn.json](../dynamic/iap-native-turn.json).

La lectura inicial fue 10.0. Tras el ensayo de recuperación y lectura, una
consulta ORM posterior devolvió 9.9951. El intento stateful adicional terminó
en `ready` sin confirmación ni escritura; su saldo posterior fue 9.8728. La
consulta ORM de E30 devolvió 9.869. El ensayo confirmado de E31 dejó un
saldo de 9.8626. El cambio agregado observado desde el primer saldo es
0.1374 créditos. No se puede atribuir con rigor a una llamada
ni estimar tokens/coste por turno: el contrato de respuesta no expone esa
telemetría y el saldo es agregado. No se compraron créditos.

La prueba de recuperación/lectura no escribió datos empresariales. El intento
stateful posterior utilizó una fuente y una categoría sintéticas, pero terminó
en ready en lugar de waiting_confirmation; no se ejecutó una escritura ni se
verificó una confirmación interactiva con IAP. La selección remota está
demostrada para el prompt, agente, fuente y herramienta de solo lectura
registrados; no mide calidad general de recuperación ni exactitud general del
enrutamiento del modelo.
