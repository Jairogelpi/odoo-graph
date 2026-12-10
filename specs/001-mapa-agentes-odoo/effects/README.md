# INV-00.06 — Herramientas y efectos

**Referencia:** Odoo Enterprise 20.0+e-20261202, Docker, base inv00_lab; captura del 10-12-2026.<br>
**Estado:** catálogo estático completo para las 41 herramientas configuradas en inv00_lab; efectos dinámicos probados solo en las rutas indicadas abajo.

## Alcance y método

La población principal son los 41 registros de herramienta de inv00_lab que
aparecen en [configuration.json](../semantic/configuration.json). Se cruzaron
con el productor de código y la forma de retorno en
[tool-outputs.json](../inventory/tool-outputs.json). Los 41 productores están
resueltos a una función fuente. La clasificación siguiente diferencia
capacidad declarada, efecto que se desprende del cuerpo fuente y efecto
observado durante una traza; no presenta la inspección estática como ejecución.

El índice estructural contiene 82 definiciones cuyo nombre empieza por
_ai_tool_ en nueve carpetas de código, además de dos funciones de entrada de
ai_crm. No equivalen a 84 herramientas activas: hay implementaciones heredadas,
helpers del despachador, código de addons desinstalados y código sin fila de
addon en el catálogo. En particular, ai_website y ai_social constan como
desinstalados; decision_lab también está desinstalado; ai_version_control no
aparece como addon resoluble en la captura. Sus métodos no se suman a las 41
capacidades configuradas.

## Inventario configurado

En la captura de la base:

| Propiedad | Recuento | Lectura correcta |
|---|---:|---|
| Herramientas configuradas y con productor resuelto | 41 | Capacidad presente en la configuración de inv00_lab. |
| use_in_ai | 40 | Puede aparecer en la superficie de agente según configuración y ámbito. |
| use_in_mcp | 7 | Se publica en la superficie MCP de esta base. |
| is_readonly | 5 | Etiqueta que MCP publica como readOnlyHint; no sustituye la lectura del método. |
| Herramientas MCP con is_readonly=false | 2 | create_records y update_records se anuncian como potencialmente destructivas. |

El despachador MCP convierte is_readonly en readOnlyHint/destructiveHint y llama
al método con tool_request_confirmed=True
(ai_mcp/models/ai_mcp_request_dispatcher.py:59-78). Por tanto, la pausa de
confirmación del chat nativo no es un control de confirmación de MCP. Las dos
herramientas de escritura están publicadas en MCP, aunque no se ejecutó una
escritura MCP en este estudio. La lectura MCP autenticada sí se probó en E10 y
E11. La confirmación nativa de las herramientas de escritura se comprobó para
update_records en E15.

## Catálogo de capacidades y efectos

“Directo” describe lo que hace el método de la herramienta. “Condición” resume
la comprobación o frontera que aparece en el código. “Evidencia” indica si la
función se siguió en fuente (F) o si esa misma herramienta se observó en una
traza (O). Las referencias de archivo son relativas a
/opt/odoo/odoo/addons y sus líneas corresponden a la captura E17.

| ID | Herramienta | Efecto directo | Condición, persistencia o salida | Evidencia |
|---:|---|---|---|---|
| 165 | ai_tool_run_view_action | Solicita navegación o apertura de una vista en el cliente web. | Efecto de interfaz; el productor devuelve client_tool, no una mutación empresarial. | F · ai/models/ai_tool.py:990 |
| 166 | ai_tool_start_session | Crea una sesión hija permitida, transmite mensaje/adjuntos y dispara otra ronda de modelo. | Persiste sesión/eventos; exige que el agente hijo esté permitido, que haya capacidad de sesión y que los adjuntos sean accesibles. | F · ai/models/ai_tool.py:60 |
| 167 | ai_tool_continue_session | Envía una nueva ronda a una sesión hija existente. | Solo sesión hija directa, permitida y en estado ready; persiste la conversación y puede causar otra llamada IAP. | F · ai/models/ai_tool.py:71 |
| 168 | ai_tool_load_skills | Añade instrucciones de las habilidades seleccionadas al contexto de la ejecución. | Cambia el contexto de la llamada; no es una escritura de negocio. | F · ai/models/ai_tool.py:947 |
| 169 | ai_tool_ask_user_question | Pide respuesta o selección al usuario y detiene la interacción. | Pausa/reanudación de sesión; el efecto posterior depende de la respuesta y de la ruta. | F · ai/models/ai_tool.py:976 |
| 170 | ai_tool_get_menu_details | Lee menús, acciones y metadatos de modelos/campos asociados. | Lectura de estructura expuesta al modelo; no modifica registros de negocio. | F · ai/models/ai_tool.py:757 |
| 171 | ai_tool_get_fields | Lee metadatos de campos del modelo. | Marcada de solo lectura y publicada en MCP; observada como lectura MCP de res.currency en E10/E11. | O · ai/models/ai_tool.py:368 |
| 172 | ai_tool_open_menu_list | Cambia la vista activa a lista con filtros/búsqueda. | Acción del cliente; no escribe registros de negocio. | F · ai/models/ai_tool.py:455 |
| 173 | ai_tool_open_menu_kanban | Cambia la vista activa a kanban con filtros/búsqueda. | Acción del cliente; no escribe registros de negocio. | F · ai/models/ai_tool.py:503 |
| 174 | ai_tool_open_menu_pivot | Abre una vista pivot y configura agrupaciones/medidas. | Acción del cliente más lectura agregada; no escribe registros de negocio. | F · ai/models/ai_tool.py:551 |
| 175 | ai_tool_open_menu_graph | Abre una vista de gráfico con filtros/agrupaciones. | Acción del cliente más lectura agregada; no escribe registros de negocio. | F · ai/models/ai_tool.py:624 |
| 176 | ai_tool_compute_report_measures | Calcula las medidas disponibles para una acción de informe. | Lectura/derivación de metadatos del modelo; el resultado se entrega al modelo. | F · ai/models/ai_tool.py:700 |
| 177 | ai_tool_adjust_search | Ajusta filtros, agrupaciones, medidas, orden o tipo de vista actual. | Cambia estado de búsqueda/interfaz; no equivale a actualizar datos empresariales. | F · ai/models/ai_tool.py:904 |
| 178 | ai_tool_get_models | Enumera modelos que el asistente puede considerar. | Lectura de metadatos; marcada de solo lectura y publicada en MCP. | F · ai/models/ai_tool.py:211 |
| 179 | ai_tool_get_menus | Lee el árbol de menús disponible. | Lectura de metadatos e interfaz; no escribe datos empresariales. | F · ai/models/ai_tool.py:296 |
| 180 | ai_tool_search | Busca registros y devuelve sus campos accesibles. | Respeta el entorno ORM; la extensión contable valida el fichero de auditoría activo y añade su contexto. Marcada de solo lectura y publicada en MCP. | F · ai_account_reports/models/ai_tool_audit.py:52 |
| 181 | ai_tool_read_binary_content | Lee contenido binario de registros accesibles y lo añade a la respuesta. | Comprueba modelo, acceso y límite de registros; puede exponer documentos al contexto del modelo. | F · ai/models/ai_tool.py:858 |
| 182 | ai_tool_prepare_record_previews | Lee metadatos de vista previa y adjunta enlaces a la respuesta. | Exige lectura ORM; efecto de presentación y divulgación de metadatos, no escritura de negocio. | F · ai/models/ai_tool.py:1264 |
| 183 | ai_tool_read_group | Agrega registros y devuelve grupos/medidas. | Lectura ORM con contexto contable validado; marcada de solo lectura y publicada en MCP. | F · ai_account_reports/models/ai_tool_audit.py:59 |
| 184 | ai_tool_compute_date | Deriva una fecha a partir de campos y operaciones permitidas. | Cómputo sin escritura de negocio. | F · ai/models/ai_tool.py:416 |
| 185 | ai_tool_update_records | Actualiza campos de los registros que coinciden con dominios solicitados. | En chat interactivo pide confirmación; automatizaciones pueden operar con auto_confirm y MCP marca confirmación como concedida. Después revalida ACL/modelo, bloquea dominios vacíos, usa sudo(False) y ejecuta write. No hay un límite universal de registros en el método; el dominio puede abarcar todo el conjunto accesible. Observada con aprobación y revocación en E15. | O · ai_agentic/models/ai_tool.py:50 |
| 186 | ai_tool_create_records | Crea registros en el modelo solicitado. | En chat interactivo pide confirmación; automatizaciones pueden operar con auto_confirm y MCP marca confirmación como concedida. Comprueba modelo/campos y usa sudo(False)/create. La entrada es una lista sin máximo universal visible en el método; hooks del modelo destino pueden ampliar el efecto. | F · ai_agentic/models/ai_tool.py:65 |
| 187 | ai_tool_generate_an_image | Llama al servicio de generación y persiste imágenes como adjuntos. | Egreso de prompt/imágenes y consumo IAP potencial; crea ir.attachment. No se observó una llamada real con saldo. | F · ai/models/ai_tool.py:1191 |
| 188 | ai_tool_web_search | Envía búsqueda/contexto a recuperación web, devuelve texto y guarda fuentes en el estado de herramienta. | Llamada externa con grounding; no se observó consumo ni política de cargo. El texto de protección es una instrucción al modelo, no una redacción programática demostrada. | F · ai/models/ai_tool.py:1208 |
| 248 | ai_tool_hydrate_artifact | Habilita artefactos de la sesión para el resto del intercambio. | Comprueba sesión y acceso a la fuente; cambia estado efímero y deja la lectura binaria para la construcción de contexto. | F · ai_artifact/models/ai_tool.py:9 |
| 251 | ai_tool_mcp_retrieve_initial_context | Entrega al cliente MCP usuario, zona horaria, empresa predeterminada, empresas disponibles y enlaces. | Solo lectura, pero transmite información de identidad/compañía al cliente externo; MCP usa la empresa por defecto al carecer de selección web activa. | F · ai_mcp/models/ai_tool.py:16 |
| 559 | ai_tool_run_trigger | Ejecuta ahora una automatización temporal seleccionada. | Exige confirmación nativa; llama action_ai_run_now y puede iniciar chat, inferencia y cualquier acción de la automatización. No se probó esta herramienta individual. | F · ai_agentic/models/ai_tool.py:77 |
| 560 | ai_tool_create_update_automation | Crea o modifica una automatización de agente. | Exige confirmación; las actualizaciones se limitan a automatizaciones del agente propio. Persiste configuración y habilita efectos futuros por cron o disparador. | F · ai_agentic/models/ai_tool.py:110 |
| 566 | ai_tool_create_livechat_lead | Crea un crm.lead desde el canal de Live Chat. | Escritura directa en el método sin pausa de confirmación allí. Para un usuario interno también puede actualizar datos vacíos de su partner; para el usuario público incorpora datos al lead. | F · ai_crm/models/crm_lead.py:13 |
| 567 | ai_tool_get_livechat_lead_creation_parameters | Lee equipos, etiquetas, prioridades y ubicación disponibles para crear el lead. | Divulga parámetros al modelo; no escribe. | F · ai_crm/models/crm_lead.py:36 |
| 816 | accounting_report_list | Enumera informes accesibles, variantes y secciones. | Lectura de configuración de contabilidad. | F · ai_account_reports/models/ai_tool.py:36 |
| 817 | accounting_report_describe | Describe opciones/líneas y guarda configuración del informe en el estado de herramienta. | Estado de ejecución efímero; el helper lo guarda en tool_context.state, no en una fila empresarial. | F · ai_account_reports/models/ai_tool.py:59 |
| 818 | accounting_report_select | Selecciona variante/sección y guarda otra configuración en el estado de herramienta. | Estado efímero de ejecución; no modifica el informe ni los asientos. | F · ai_account_reports/models/ai_tool.py:87 |
| 819 | accounting_report_get_values | Lee importes de informe mediante el método nativo de solo lectura. | Devuelve cifras empresariales al modelo; valida columnas y configuración guardada. | F · ai_account_reports/models/ai_tool.py:116 |
| 820 | accounting_report_expand_line | Recupera filas de detalle de una línea de informe. | Lectura de cifras y detalles; valida referencias efímeras de línea. | F · ai_account_reports/models/ai_tool.py:154 |
| 821 | accounting_report_open | Abre el informe configurado en la interfaz del cliente. | Devuelve acción de navegación; no contabiliza ni cambia registros del informe. | F · ai_account_reports/models/ai_tool.py:180 |
| 822 | accounting_audit_set_working_file | Selecciona o limpia el fichero de trabajo contable de la sesión. | Escribe ai.session.request_context con sudo tras validar lectura, tipo audit y coincidencia de compañías; afecta a consultas posteriores del mismo contexto. | F · ai_account_reports/models/ai_tool_audit.py:66 |
| 823 | accounting_audit_create | Crea un fichero de trabajo de auditoría y sus comprobaciones nativas. | Pide confirmación, exige una empresa sin ramas y valida create; persiste account.return y comprobaciones. | F · ai_account_reports/models/ai_tool_audit.py:140 |
| 824 | accounting_audit_get_checks | Lee progreso, resultados, notas y adjuntos de las comprobaciones. | Lectura del fichero de auditoría y su ciclo; no escribe. | F · ai_account_reports/models/ai_tool_audit.py:179 |
| 825 | accounting_audit_get_check_action_detail | Lee detalle de la acción de una comprobación y, en acciones de ventana, vistas/esquema de búsqueda. | Las acciones ejecutables desconocidas no se ejecutan; métodos nativos explícitamente reconocidos devuelven navegación/detalle. | F · ai_account_reports/models/ai_tool_audit.py:224 |
| 826 | accounting_audit_update_checks | Guarda notas y resultado de comprobaciones y limpia aprobadores. | Pide confirmación, comprueba empresa/fichero no revisado y acceso write. El propio código aclara que guardar hallazgos de IA no equivale a aprobación humana. | F · ai_account_reports/models/ai_tool_audit.py:258 |

## Efectos indirectos y fronteras

1. **ORM y automatizaciones.** create/write normales preservan ACL, reglas de
   registro, validaciones y lógica heredada del modelo. En modelos arbitrarios,
   esa lógica puede calcular campos, generar chatter, lanzar automatizaciones,
   crear relaciones o llamar integraciones. El catálogo no atribuye esos efectos
   hasta que exista una traza del modelo y configuración concretos.
2. **Automatización.** Run trigger delega a la acción agéntica configurada;
   create/update automation cambia el plano de control y habilita ejecuciones
   futuras. Su efecto total depende del modelo, disparador, dominio, skills,
   herramientas y datos existentes.
3. **Live Chat y CRM.** La creación de lead puede incluir datos del visitante y,
   si ejecuta un usuario interno, completar campos aún vacíos del partner
   asociado. El invitado y el empleado tienen rutas de datos distintas.
4. **Inferencia e IAP.** Las sesiones hijas, llamadas de agente, generación de
   imágenes, búsqueda web y embeddings pueden enviar datos a servicios remotos.
   Las solicitudes externas y su coste no se revierten al hacer rollback de la
   transacción PostgreSQL.
5. **Herramientas de lectura.** Una lectura no altera negocio, pero su respuesta
   puede salir hacia el proveedor de inferencia o el cliente MCP. La ausencia de
   write no significa ausencia de impacto sobre confidencialidad.
6. **Interfaz.** client_tool, enlaces de vista previa, apertura de informes y
   actualizaciones de búsqueda producen efectos visibles en el navegador; no se
   cuentan como escritura del servidor.
7. **Auditoría.** El contexto working_file_id persiste en la sesión y modifica
   cómo las consultas siguientes interpretan el trabajo activo. La escritura
   de resultados de auditoría limpia approver_ids y no acredita una aprobación
   humana.
8. **Transacciones y atribución.** Los savepoints de create/update protegen
   escrituras frente a errores de integridad; no neutralizan los hooks del
   modelo. E23 demuestra que entregas externas pueden ocurrir tras commit y
   fallar separadamente del resultado empresarial. Registro de evento,
   confirmación, commit y efecto externo son señales distintas.
9. **Alcance de escritura y repetición.** update_records admite varios modelos,
   dominios y cambios por llamada y no fija un máximo universal de filas en el
   método. create_records acepta una lista de valores. Ambos aplican ACL y
   reglas ORM bajo la identidad de ejecución y el bloqueo de modelos; el scope
   adicional de ai_agentic solo restringe ciertos agentes que usan la skill
   Self Update. No se encontró una clave genérica de idempotencia en esos
   productores: reintentar una creación puede duplicar registros y reintentar
   una escritura puede volver a activar hooks.
10. **Confirmación según disparador.** Una tarjeta de chat es un control de
    interacción, no una propiedad universal de la herramienta. MCP entrega
    confirmación concedida al despachador; las automatizaciones pueden usar
    auto_confirm; la acción Live Chat de CRM crea el lead directamente en su
    método. El permiso ORM sigue siendo una comprobación separada.
11. **Instrucciones y datos no confiables.** Web Search incluye reglas de
    seguridad en el prompt del submodelo, pero no se verificó un filtro
    programático que elimine datos privados del texto enviado. Las fuentes y
    documentos son datos de contexto, no una frontera de autorización.
12. **Efectos fuera del catálogo de herramientas.** Campos IA, acciones IA
    directas, cron y callbacks pueden escribir por otras rutas; aparecen en
    [INV-00.04](../dynamic/README.md) y no deben atribuirse a una herramienta
    solo porque coincidan en el turno.

## Trazas que confirman categorías de efecto

| Categoría | Observación | Fuente |
|---|---|---|
| Escritura tras aprobación | update_records cambió una categoría sintética exactamente una vez; al retirar el permiso antes de confirmar, la operación fue denegada y se conservó el valor original. | [INV-00.04, E15](../dynamic/README.md#del-mensaje-al-efecto) |
| Automatización/worker | Un worker real procesó una automatización de prueba; otra conexión comprobó el valor confirmado en PostgreSQL. | [INV-00.04, E19](../dynamic/README.md#worker-y-rutas-directas) |
| Lectura MCP | Cliente OAuth/Bearer autenticado leyó metadatos permitidos de res.currency; la revocación devolvió 401. | [INV-00.02/04, E10-E11](../quickstart.md#7-verificar-oauth-mediante-descubrimiento) |
| Efecto externo diferido | El webhook respondió después del commit; la prueba separó commit, rollback, respuesta HTTP y persistencia. | [Auditoría de atribución, E23](../compatibility/README.md#u4--atribución-empresarial) |

Estas trazas validan las clases correspondientes; no son ejecuciones de las 41
herramientas. No se ejecutaron herramientas de escritura MCP, create_records,
CRM lead, auditoría contable, generación de imagen o búsqueda web en un turno
real. Las llamadas reales de inferencia IAP y el saldo del build Odoo.sh
requieren acceso autenticado y evidencia propia.

## Fuentes adicionales no configuradas

El inventario de código incluye capacidades que no aparecen como herramientas
configuradas en inv00_lab:

| Código fuente | Estado observado | Capacidades potenciales |
|---|---|---|
| ai_website (21 definiciones) | Addon desinstalado. | ai_tool_generate_image, get_snippets, search_backend_routes, get_backend_route_docs, search_images, create_image_attachments, request_ai_scripts, scrape_website_pages, create_page, apply_html_to_page, read_custom_css, get_website_menus, edit_website_menus, write_custom_css, apply_brand_kit, get_site_profile, get_page_html; ai_tool_webform añade apply_html_to_page, get_snippets, set_webform_action y get_webform_info. Incluye scraping, llamadas auxiliares, adjuntos, creación/edición de páginas y menú, CSS, temas y formularios; puede cambiar contenido público. |
| ai_social (1 definición) | Addon desinstalado. | ai_tool_social_livechat_add_human: asigna/añade una persona a una conversación de Live Chat. |
| decision_lab (1 definición) | Addon desinstalado. | ai_tool_run de laboratorio; no es una capacidad nativa configurada. |
| ai_version_control (14 definiciones) | Hay código estructural, pero la captura no resolvió una fila de addon/manifiesto en la base. | update_records/create_records/create_update_automation, search/read_group/read_binary_content/get_fields/get_models y wrappers run en activity, field_rules, injection, mcp, operations, permissions y service; incluye políticas, permisos, MCP e interceptación, pero no se atribuye al runtime de Odoo. |

En ai_website, edit_website_menus contiene create/write/unlink, write_custom_css
persiste CSS, create_page y apply_html_to_page pueden editar contenido de
página, scrape_website_pages persiste el resultado del lote, y apply_brand_kit
usa una confirmación antes de guardar SCSS. Esos efectos se identificaron en
fuente; al estar el addon desinstalado no se probaron en inv00_lab.

Las otras seis definiciones de ai que aparecen en el índice son capas base de
search/read_group/update_records/create_records o helpers de
ir.actions.server (_ai_tool_show_warning y _ai_tool_run), no herramientas
adicionales. Sus implementaciones se combinan con los métodos heredados
resueltos en los productores configurados.

## Estado de cierre y límites verificables

Queda cubierto el catálogo estático de cada herramienta configurada, las
fronteras principales de datos/confirmación/identidad, las capacidades MCP
publicadas y las clases de efecto observadas. No se afirma que todas las
combinaciones de modelo destino, automatización, canal, compañía y permisos
hayan sido ejecutadas. El efecto indirecto de un modelo arbitrario solo se
cierra con la configuración y una traza de ese modelo. La salida externa de
IAP/Web Search, el cargo real y la ejecución del build Odoo.sh siguen siendo
límites empíricos; están vinculados en [compatibilidad y cuestiones
abiertas](../research.md#compatibilidad-y-cuestiones-abiertas).
