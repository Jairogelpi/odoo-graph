# Contratos de las rutas y herramientas de agentes

Compilación observada `20.0+e-20261202`. El [índice estático](structure.jsonl.gz)
identifica la declaración y el [registro](registry-contracts.json.gz) identifica
la ruta efectiva. La tabla desglosa las 11 reglas enfocadas en agentes del
grafo. Los contratos de las 41 herramientas de `inv00_lab` están en
[salidas de herramientas](tool-outputs.json), con el símbolo productor, su
línea, la anotación cuando existe, las formas de retorno derivadas y las
escrituras en el contexto de la herramienta cuando se identifican en código.

| Superficie nativa | Entrada y control | Salida o efecto |
|---|---|---|
| Iniciar avance de sesión, `ai/controllers/thread.py:start_session_advance` | ID de canal y de mensaje, contexto opcional de vista o configuración. Resuelve el canal visible y el mensaje accesible para el solicitante. | Devuelve `loop_state`. En el escenario probado ese valor identifica la espera del modelo. El resultado empresarial llega después. |
| Callback de IAP, `thread.py:completion_result_ready` | Identificador de la petición, resultado o error y firma. Valida la sesión pendiente y restaura el entorno del solicitante. | Procesa la respuesta de la ronda. El cambio de estado, los eventos y los efectos se consultan en Odoo. La respuesta HTTP por sí sola no certifica el efecto. |
| Reanudar interacción, `thread.py:resume_pending_interaction` | Canal, sesión, token de reanudación, tipo y valor de respuesta. Comprueba canal visible, estado y token de la interacción. | Devuelve `interactionConsumed` y `loop_state`. Consultar el evento de herramienta y el registro de negocio para saber si hubo escritura. |
| Respuesta directa, `ai/controllers/ai.py:get_direct_response` | Prompt, interfaz o modelo opcionales, formato y esquema opcional. El controlador rechaza pedir formato HTML junto con un esquema estructurado. | Texto de la respuesta directa o HTML cuando se solicita ese formato. |
| Transcribir audio, `ai.py:transcribe` | Audio codificado e idioma opcional. Requiere usuario interno. | `status=success` con `text`, o `status=insufficient_credit`. |
| Transcribir una llamada, `ai.py:transcribe_call` | Modelo de llamada permitido e ID de registro accesible. | Devuelve `OK` y programa el procesamiento de los artefactos pendientes. |
| Crear sesión de transcripción, `ai.py:get_session_token` | Idioma y prompt de transcripción. Requiere usuario interno. | `status=success` con credenciales de sesión y transacción, o `status=insufficient_credit`. |
| Informar consumo de transcripción, `ai.py:report_usage` | Credencial de transacción y datos de uso. Requiere usuario interno. | Remite el consumo a IAP y termina sin payload funcional de retorno. |
| Resumir una transcripción, `ai.py:get_transcription_summary` | Compositor de voz, instrucciones, texto y contexto opcional de botón. Requiere usuario interno. | Resumen con formato HTML. |
| Notificar lote de fuentes listo, `ai.py:url_scraper_result_ready` | UUID de un lote de captura en estado enviado. | Programa el cron de procesamiento. El contenido se incorpora por la vía del lote. |
| Actualizar registros, `ai_tool_update_records` | Esquema JSON de la acción y contexto de confirmación. El modelo objetivo se determina con los argumentos de la invocación. | Vista previa sin escritura o intento de cambio. El evento registra `success`; la verificación del efecto lee el estado empresarial. |
| Ejecutar herramienta MCP, `ai_mcp/models/ai_mcp_request_dispatcher.py:_mcp_tools_call` | Nombre de herramienta, argumentos y credencial Bearer de ámbito `mcp`. Aplica el catálogo publicado y los permisos del ejecutor. | Devuelve `content` e `isError`. La prueba con `ai_tool_get_fields` devolvió metadatos de `res.currency`. |

Evidencia de [inicio, callback, confirmación y escritura](../dynamic/README.md)
y de [OAuth y lectura MCP](../quickstart.md#7-verificar-oauth-mediante-descubrimiento).
Los contratos internos de chat están acotados a esta compilación. En
transcripción y otras llamadas a IAP, la tabla describe la salida del
controlador local. Las formas derivadas se conservan separadas de los
esquemas declarados y de los resultados comprobados por ejecución.
