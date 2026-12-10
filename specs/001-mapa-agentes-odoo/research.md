# INV-00 · Mapa de integración de los agentes nativos de Odoo 20

**Fecha** 2026-12-10 · **Compilación** Odoo Enterprise `20.0+e-20261202`<br>
**Entorno** Docker local · **Estado** Mapa inicial verificado en el alcance indicado

El [inventario de la instalación](inventory/README.md) amplía el alcance de
INV-00.01 e INV-00.02 a todos los addons visibles en el contenedor. Los recorridos
de este mapa conservan el foco en los agentes.

[INV-00.03](semantic/README.md) reúne la arquitectura semántica en un grafo
consultable. [INV-00.04](dynamic/README.md) conserva el grafo dinámico y las
trazas de chat, automatizaciones y herramientas. Los casos de escritura y
denegación se verificaron con datos sintéticos en PostgreSQL.

[INV-00.05](context/README.md) reúne el mapa de contexto, recuperación,
llamadas de modelo, costes observables y oportunidades de optimización.
[INV-00.08](integration/README.md) ofrece el catálogo de integración con
capacidades y evidencia por punto.

Odoo compone el agente a partir de configuración, habilidades, fuentes y
acciones de servidor. El chat usa una sesión persistida. Una acción IA directa
puede ejecutar herramientas sin una sesión de chat, y MCP despacha herramientas
de clientes externos. `ir.actions.server._ai_tool_run` es un punto común para
las seis variantes de despacho que se ensayaron en L0.1. Los campos IA,
la incorporación de contexto y los efectos al margen del ORM requieren
evidencia adicional.

## Recorridos

| Entrada | Secuencia en la compilación inspeccionada | Límite |
|---|---|---|
| Chat interno | PI-01 → PI-02 → PI-03/PI-10/PI-11 → PI-04 → PI-05/PI-08 según respuesta → PI-06 | Puede iniciar una subsesión de título. La prueba previa ejercitó el flujo de Odoo con proveedor simulado. |
| Automatización de agente | PI-07 → sesión agéntica PI-03/PI-04 → PI-08 → PI-06 | La ruta del agente automatizado crea la sesión con `auto_confirm=True`. |
| Acción IA síncrona o respuesta directa | PI-14 → PI-04 → PI-08 si hay herramienta → resultado al llamador | El flujo directo no requiere un canal de chat. El caso síncrono de L0.1 carecía de ID de sesión y agente. |
| Cliente externo MCP | PI-09 → descubrimiento y autorización OAuth → PI-08 → resultado al cliente | El cliente de laboratorio siguió las URLs anunciadas, obtuvo un token Bearer mediante PKCE S256 y leyó metadatos de una herramienta nativa. Se ensayó también la autenticación Bearer directa como comprobación independiente. |
| Campo IA o generación contextual | PI-15/PI-18 → PI-14/PI-04 → resultado al consumidor | Puede producir un valor o texto sin pasar por PI-08. |
| Canales y extensiones opcionales | PI-16/PI-19/PI-21/PI-22 → sesión, respuesta directa o herramientas según módulo | Cobertura por componente. Parte del grupo solo se inspeccionó en fuente. |

El contexto empresarial y los permisos aplicables atraviesan estos recorridos
(PI-12). La correlación de herramientas, resultados y efectos posteriores
requiere atender a PI-17 y PI-20.

## Mapa de puntos de integración

Las rutas de fuente son relativas a `/opt/odoo/odoo/addons`. Todos los puntos
se refieren a la compilación de E1. **Documentado** identifica una superficie
funcional o un protocolo publicado. **Interno** identifica una ruta de cliente,
método, estado o contrato privado de esta compilación. **Frontera** indica
un límite de atribución o control. Las referencias E1–E34 indican el tipo de
verificación efectuada para cada punto.

| ID | Punto y categoría | Qué cubre y dónde termina | Evidencia |
|---|---|---|---|
| PI-01 | Configuración de `ai.agent`, `ai.skill`, `ai.composer` y `ai.prompt.button`. Documentado para configurar agentes y skills. | Prompt, habilidades, herramientas, agentes permitidos y accesos de interfaz. Los campos y métodos concretos requieren comprobar la compilación. `ai/models/ai_agent.py`, `ai_skill.py`, `ai_composer.py`. | E2, E3, E6 |
| PI-02 | Lanzamiento y entrada del chat. Interno. | `action_launch_ai_chat` crea canal y sesión. `ai/controllers/thread.py:45` recibe `/ai/start_session_advance`, restaura el contexto del navegador y entrega el turno. La entrada directa tiene otro recorrido. | E3, E4, E5 |
| PI-03 | Preparación de cada ronda. Interno. | `ai/models/ai_session.py:655`, `_submit_agent_request`, compone historial, instrucciones, fuentes, contexto efímero y herramientas. La herencia se ejercitó para chat raíz antes de inferencia. Una llamada directa puede omitirla. | E3, E5 |
| PI-04 | Transporte y ciclo de inferencia. Interno y frontera. | El método _save_and_submit_request persiste estado y difiere envío hasta después del commit. El transporte nativo usa IAP y el callback vuelve al procesador de resultados. La vía directa usa el loop agéntico síncrono. E27 ejecutó embeddings y una respuesta real con recuperación y herramienta de solo lectura. El saldo agregado cambió entre lecturas; no hay uso ni coste desglosados por petición. | E3, E5, E6, E12, E27 |
| PI-05 | Herramientas, pausas, confirmación y reanudación. Interno. | `ai_session.py:805,901` y `/ai/resume_pending_interaction` gestionan el lote y la interacción pendiente. El control de escritura autorizado produjo el cambio. Al retirar el grupo después de otra vista previa, la herramienta nativa rechazó la escritura y el registro quedó intacto. | E3, E4, E5, E13 |
| PI-06 | Historial, eventos y publicación del resultado. Interno. | `ai.session.event`, `_get_history`, `_finish_exchange`, `discuss.channel` y `mail.message` ayudan a correlacionar lo registrado. Un mensaje final no prueba por sí solo el efecto empresarial. | E2, E3, E5 |
| PI-07 | Automatizaciones y acciones programadas. Documentado para configurar. | `ai_agentic/models/base_automation.py` y `ir_actions_server.py:87` conectan disparador, agente, canal y sesión. La acción de servidor de una automatización conservó el usuario y la compañía solicitados y activó `auto_confirm`. Al revocar el acceso a esa compañía, el método nativo de completado rechazó el callback antes de procesarlo. | E2, E3, E4, E6, E13 |
| PI-08 | Catálogo y despacho de herramientas. Configuración documentada, despacho interno. | `use_in_ai`, `ai_tool_name`, `ai_tool_schema`, `ir.actions.server._ai_tool_run` y operaciones de `ai.tool`. Las acciones múltiples pueden reentrar. Registrar una invocación no basta para atribuir efectos o demostrar permisos efectivos. | E2, E3, E4, E6 |
| PI-09 | MCP nativo. Protocolo documentado, despacho interno. | `ai_mcp/controllers/mcp_controller.py:19`, OAuth y `ai_mcp_request_dispatcher.py:40,67`. Publicación mediante `use_in_mcp` y ejecución según el usuario del token. L0.1 vio despacho preconfirmado sin ID de sesión. Se verificó una lectura con Bearer directo y otra con OAuth por descubrimiento, consentimiento, PKCE S256 y revocación. OAuth requirió que la URL anunciada coincidiera con el puerto externo `8070`. La base volvió a anunciar `8069` al restaurar la configuración original. | E2, E3, E4, E6, E9, E10, E11 |
| PI-10 | Fuentes e indexación. Configuración documentada, recuperación interna. | `ai.agent.source` → `ai.embedding`; `_build_rag_context`, `_get_similar_chunks` y estados de indexación. Incluye adjuntos y web en el núcleo. El corpus, sus permisos y los fragmentos utilizados condicionan la trazabilidad. | E2, E3, E4, E6 |
| PI-11 | Datos de registro y contexto efímero. Interno. | `ai_session.py:1056`, `_get_context_input`, y `ai/models/models.py:88,187`, `_ai_read` y `_get_ai_context`. El registro actual puede incorporarse al turno sin una herramienta de consulta. | E3, E4, E5 |
| PI-12 | Identidad, autorización y compañía. Frontera. | Contexto de sesión o token, `ir.access`, permisos efectivos de registros y acotación de herramientas. Los modos de acceso del registro técnico de la acción y de los registros de negocio pueden diferir. El ensayo cubrió retirada de grupo antes de la escritura y pérdida de compañía antes de completar una acción automatizada. | E2, E3, E4, E5, E13 |
| PI-13 | Habilidades cargadas y subagentes. Configuración documentada, ciclo interno. | `ai.agent.allowed_agent_ids`, habilidades disponibles y cargadas, `ai.session.parent_session_id` y `_merge_child_result`. Pasaron las pruebas nativas de límites y confirmación delegada. En el caso adicional, el subagente autorizado conservó usuario y compañía sin `sudo` en el entorno de completado. Un agente fuera de la lista fue rechazado. | E2, E3, E6, E13 |
| PI-14 | Respuestas directas y selección síncrona. Superficie funcional documentada, métodos internos. | `/ai/get_direct_response`, `ai.session._get_direct_response` y `ir.actions.server._run_action_ai_multi`. Distinguir la entrada de respuesta directa de la llamada de acción IA. Confirmación y persistencia dependen de la ruta. | E3, E4, E6 |
| PI-15 | Campos, propiedades y actualización por acción. Configuración documentada, ejecución interna. | `ai_fields/models/models.py:137,204,241` y `ai_server_actions/models/ir_actions_server.py:26`. L0.1 observó escritura mediante ORM fuera del despacho de herramientas para un campo IA. | E2, E3, E4, E6 |
| PI-16 | Canales adicionales. Configuración documentada según módulo. | `ai_livechat`, `ai_crm_livechat`, `ai_portal` y `ai_website`. La prueba CORS de Live Chat confirmó que el callback restaura usuario público e invitado y publica la notificación en el canal previsto. Una comprobación separada de la búsqueda nativa no devolvió a ese contexto público el contacto sintético visible para un usuario interno. | E2, E3, E6, E13 |
| PI-17 | Artefactos de sesión. Interno. | `ai_artifact/models/ai_session.py` y `ai.session.artifact` amplían almacenamiento y publicación. Correlacionar cada artefacto con su sesión cuando exista. El artefacto por sí solo no demuestra un cambio empresarial. | E2, E3 |
| PI-18 | IA en plantillas y transcripción. Funciones documentadas, ejecución interna. | `ai.agent._eval_ai_prompts`, controladores `/ai/transcription/*` y complementos como `voip_ai`. Pueden generar texto o audio fuera del recorrido de una herramienta de chat. | E3, E4, E6 |
| PI-19 | Fuentes de aplicaciones opcionales. Interno. | `ai_documents_source`, `ai_agentic_documents`, `ai_agentic_knowledge` y complementos de conocimiento amplían las fuentes o capacidades. Cada conector requiere verificar permisos, indexación y cobertura por separado. | E3, E6 |
| PI-20 | Cambios empresariales y efectos externos. Frontera. | Odoo conserva el estado de negocio. Resultados de herramientas y eventos no cubren todos los efectos. L2 documenta cambios por SQL sin evento ORM. Los efectos diferidos y externos necesitan su propia verificación. | E4, E8 |
| PI-21 | Superficies verticales. Depende de cada módulo. | Botones de prompt y extensiones por dominio en `ai_purchase`, `ai_stock`, `ai_sale*`, contabilidad, CRM y calendario. El inventario nativo incluye otras familias, como Helpdesk, marketing, documentos, ESG, web y RR. HH. La presencia del módulo no prueba capacidad autónoma de decisión. | E2, E3, E6 |
| PI-22 | Agentes y herramientas de autoconfiguración. Interno. | `ai_agentic/models/ai_agent.py` y `ai_agentic/models/ai_tool.py:_check_tool_scope`. Skills y herramientas de configuración pueden cambiar el agente o preparar automatizaciones. El catálogo y el ámbito efectivo necesitan verificarse antes de exponerlos a cada rol. | E2, E3, E4 |
| PI-23 | API externa de modelos. Contrato documentado. | JSON-2 y métodos públicos. Disponibilidad por plan, modelo, método y permisos. | E34 |
| PI-24 | Extensión de la interfaz web. Mecanismos web y componentes internos. | Registros, servicios, assets y compositores capturados en el cliente de la compilación local. Odoo Online no admite módulos personalizados. | E16, E17, E34 |

## Evidencia y decisiones

| ID | Fuente y resultado |
|---|---|
| E1 | Comprobación actual del servicio. `/web/webclient/version_info` devolvió `20.0+e-20261202`. [Reproducción](quickstart.md). |
| E2 | Metadatos de módulos, modelos y campos de `inv00_lab`, consultados en una transacción de solo lectura y revertida. Entre otros, están instalados `ai`, `ai_agentic`, `ai_mcp`, `ai_fields`, `ai_server_actions` y `ai_artifact`. [Reproducción](quickstart.md). |
| E3 | Inspección estática del árbol nativo montado en `/opt/odoo`. Se comprobaron los símbolos y rutas de la tabla y los cuatro hashes del núcleo comparados con E5. La documentación y el código de extensiones opcionales no implican instalación ni ejecución. [Reproducción](quickstart.md). |
| E4 | L0 y L0.1. L0.1 ejercitó seis variantes de despacho, campo IA y contexto en Odoo aislado, con respuestas del modelo simuladas. El resultado más acotado de L0.1 corrige la afirmación preliminar de captura universal de L0. |
| E5 | INV-01.01 y log de 52 pruebas. El ensayo de chat usó Odoo real con transporte simulado. Los cuatro hashes históricos coinciden con la instalación inspeccionada. La coincidencia no incluye módulos de laboratorio ni datos. |
| E6 | Documentación pública 20.0 para delimitar las superficies documentadas. [IA de Odoo](https://www.odoo.com/documentation/20.0/applications/productivity/ai.html), [acciones IA](https://www.odoo.com/documentation/20.0/applications/productivity/ai/server-actions.html), [servidor MCP](https://www.odoo.com/documentation/20.0/applications/productivity/ai/mcp_server.html). |
| E7 | Resultados E02 v0.10, ADR-001 v0.10 y consolidado hasta INV-03.03. E02 tuvo inferencia real con un comparador genérico. El brazo A nativo quedó bloqueado. H01 quedó inconclusa y se retiró posteriormente. Se conserva la falta de generalización observada del enrutador. |
| E8 | Modelo formal L1, laboratorio L2, modelo revisado L2.1.5 y diferenciación L2.1.7. Conservan contraejemplos de cobertura, límites del ORM y alternativas. |
| E9 | Descubrimiento y puertos. Docker publica el `8070` del host hacia el `8069` del contenedor. La conexión TCP en el host solo se estableció por `8070`. La base `inv00_lab` contiene `web.base.url=http://localhost:8069`, y `ai_mcp/utils/oauth_utils.py:44` toma el valor de ese parámetro para construir las URLs OAuth y MCP. Tras seleccionar la base, ambos documentos de metadatos devolvieron HTTP 200 y anunciaron `8069`. [Reproducción](quickstart.md). |
| E10 | Ejecución MCP actual. Cliente HTTP en `localhost:8070`, base `inv00_lab`, usuario interno de laboratorio `inv00_no_account`, credencial temporal Bearer de ámbito `mcp` emitida en Odoo. Sin credencial se obtuvo HTTP 401. Con ella, las tres peticiones devolvieron HTTP 200. `initialize` negoció el protocolo `2025-11-25`. `tools/list` enumeró siete herramientas. `tools/call` devolvió `isError=false` y los metadatos de 17 campos de `res.currency`, incluido `name` de tipo `char`. Tras revocar la credencial se obtuvo HTTP 401 y quedaron cero credenciales temporales de la prueba en la base. [Reproducción](quickstart.md). |
| E11 | OAuth completo en `inv00_lab` con cliente HTTP prerregistrado y usuario interno temporales. Con `web.base.url` en `8070`, el cliente siguió `resource_metadata` del HTTP 401, descubrió el recurso y el emisor y usó los endpoints publicados. Se verificaron consentimiento, callback de loopback, coincidencia de `state` y emisor, canje con PKCE S256, rechazo del reuso del código, lectura MCP y revocación. La prueba dejó cero registros temporales y restauró la URL `8069`. [Resultados y reproducción](quickstart.md#7-verificar-oauth-mediante-descubrimiento). |
| E12 | Diagnóstico de inferencia con endpoint oficial y ORM nativo. En `inv00_lab` no había cuenta `odoo_ai` y `get_credits('odoo_ai')` devolvió 0 localmente. En `inv00_routes_20261210` había una cuenta y su consulta de saldo también devolvió 0. Ninguna base tenía crédito para el ensayo de inferencia ni para medir consumo. [Comprobación de IAP](quickstart.md#8-comprobar-la-disponibilidad-de-iap). |
| E13 | Permisos en `inv00_routes_20261210`, base nueva con módulos nativos. Siete pruebas de Odoo pasaron con proveedor simulado. Cuatro comprobaciones transaccionales añadieron revocación de grupo entre vista previa y escritura, revocación de compañía entre inicio y callback de automatización, identidad de subagente y búsqueda con contexto de invitado. Se revirtieron los datos de las cuatro comprobaciones. [Método y resultados](quickstart.md#9-verificar-identidad-y-permisos-locales). |
| E14 | Cruce de estados de `inv00_lab`, catálogo del resolvedor Odoo y declaraciones estáticas en las rutas de addons. [Entorno, inventario y reproducción](inventory/README.md). |
| E15 | Rastro dinámico en dos casos sobre Odoo nativo con respuestas simuladas. El contexto incluyó un fragmento sintético. El mismo ID de llamada enlazó vista previa, confirmación y resultado de herramienta. El efecto se verificó por SQL, incluida la conservación del valor original tras revocar el permiso. Dos pruebas nativas complementarias ejercitaron las rutas HTTP. [Traza y condiciones](dynamic/README.md). |
| E16 | Inventario ampliado de campos relacionales, dependencias de servicio y contratos declarados. La captura del registro activo contiene 686 modelos, 4.436 campos relacionales y 462 reglas HTTP. El grafo verificó los enlaces entre dependencias, configuración de agentes y efectos observados, conservando el tipo de evidencia de cada relación. [Inventario](inventory/README.md) y [grafo consultable](semantic/README.md). |
| E17 | Cierre de cobertura local de INV-00.02 e INV-00.03. Se capturaron registros efectivos del cliente web interno y del acceso público, se identificaron los productores de salida de las 41 herramientas configuradas y se verificó la consulta ORM de permiso por identidad, compañía y registro antes y después de retirar el grupo. El grafo incorpora las tres evidencias. [Inventario](inventory/README.md) y [consultas semánticas](semantic/README.md). |
| E18 | INV-00.04. Rutas nativas de automatización por escritura y trabajo programado verificadas con respuestas simuladas, efecto SQL y rollback. Un control de revocación de compañía bloqueó el callback previo al despacho de herramientas. Los resultados se enlazan con las trazas verificadas de chat, delegación, Live Chat y OAuth/MCP. [Grafo dinámico y trazas](dynamic/README.md). |
| E19 | Acción IA síncrona y campo IA reproducidos con el transporte nativo y simulador de loopback. Un `WorkerCron` real ejecutó la regla programada, y una conexión posterior comprobó el efecto confirmado en PostgreSQL. El preflight de IAP oficial siguió a cero créditos en las dos bases consultadas. [Evidencias y alcance](dynamic/README.md). |
| E20 | INV-00.05 verificó por SQL de solo lectura el esquema vectorial, el estado del corpus y el alcance de la medición local. Vinculó el flujo de contexto a las trazas con transporte simulado, con 3 solicitudes del worker cron, 2 de una acción directa y 1 de un campo. La medición real se aplazó. [Mapa y reproducción](context/README.md). |
| E21 | La auditoría de INV-00.05 amplió el mapa con contexto inicial y multimodal, similitud de tickets y llamadas auxiliares. Un ensayo del método nativo con vectores sintéticos confirmó los filtros y el límite de recuperación, con reversión y comprobación posterior de la tabla persistente. [Ensayo local](context/README.md#ensayo-local-de-recuperación-sin-proveedor). |
| E22 | Odoo devolvió el pasaje esperado primero en diez preguntas con embeddings generados localmente y candidatos ajenos al tema en dos preguntas sin evidencia. La cuenta IAP oficial de `inv00_lab` devolvió 0 créditos, por lo que la elección de herramientas y el consumo nativos quedaron sin prueba. [Datos de recuperación](context/retrieval-e5.md) · [Preflight IAP](dynamic/iap-preflight.json). |
| E23 | Se repitió el preflight oficial y se ejecutaron ensayos HTTP de revocación, DCR y CIMD, y pruebas de canales adicionales y efectos parciales, diferidos y externos. Las suites finales registraron 23 y 15 pruebas sin fallos. El ensayo webhook incluyó commit y rollback con comprobación PostgreSQL desde otra conexión. [Evidencia U1–U4](compatibility/README.md). |
| E24 | INV-00.06 cruzó 41 herramientas configuradas con productores fuente, indicadores y trazas existentes: 40 se habilitan para AI, 7 para MCP y 5 llevan la marca is_readonly. El índice contiene 82 definiciones cuyo nombre empieza por _ai_tool_ en nueve carpetas y dos funciones de entrada adicionales de ai_crm; separa helpers, herencia, addons desinstalados y código sin addon resoluble. El despachador MCP publica readOnlyHint/destructiveHint y entrega tool_request_confirmed=True; dos escrituras MCP se ofrecen sin pausa de confirmación de chat y no se ejecutaron. [Catálogo de capacidades y efectos](effects/README.md). |
| E25 | Preflight histórico del 2026-12-10: ambas bases consultadas devolvieron saldo 0 antes de que los créditos aparecieran en inv00_lab; no hubo inferencia en ese momento. La ficha pública mostraba 20 créditos gratuitos y la documentación los vincula a una cuenta/servicio y base. E26 y E27 documentan las comprobaciones posteriores autenticadas y la actividad real. [Catálogo IAP](https://iap.odoo.com/iap/in-app-services/867) · [Documentación IAP 20.0](https://www.odoo.com/documentation/20.0/applications/essentials/in_app_purchase.html). |
| E26 | Acceso autenticado al build Odoo.sh en el build de referencia mediante SSH con la clave local registrada. Odoo 20.0 y PostgreSQL 16.16 respondieron; la consulta ORM nativa encontró los módulos AI indicados en el informe y el saldo de odoo_ai devolvió 0 para esa base. El puerto PostgreSQL público no estaba expuesto; la lectura se realizó desde el shell Odoo. No se inició inferencia ni se compraron créditos allí. [Matriz de alojamiento](compatibility/README.md#u3--identidad-canales-y-alojamiento) · [preflight](dynamic/iap-preflight.json). |
| E27 | En inv00_lab, la cuenta nativa de Odoo AI tenía 10.0 créditos antes del primer ensayo. Se generaron embeddings reales de documento/consulta, se recuperó la fuente sintética y el modelo remoto eligió ai_tool_get_fields sobre res.currency; Odoo ejecutó la lectura y devolvió respuesta citada. La lectura posterior inmediata se informó como 10.0 y una consulta ORM posterior registró 9.9951 (delta agregado de intervalo 0.0049). No se puede atribuir a una llamada ni medir tokens/coste. No se escribieron datos de negocio; se revirtieron los datos sintéticos. [Traza nativa IAP](dynamic/iap-native-turn.json) · [contexto](context/README.md#comprobación-iap-con-recuperación-y-selección-remotas). |
| E28 | Cliente CIMD de laboratorio con documento sintético servido por HTTPS externo real. Odoo siguió los descubrimientos, descargó el documento por HTTPS y completó consentimiento, PKCE, token, lectura MCP y revocación; una llamada posterior recibió 401. El cliente fue un fixture controlado, no una integración de producción pública. La base, la configuración y las claves de prueba se retiraron/revirtieron; se detuvieron el servidor y el túnel. La limpieza local dejó artefactos temporales pendientes tras el rechazo automático de la operación de borrado. [Prueba CIMD](compatibility/README.md#u2--mcp-con-dcr-y-cimd). |
| E29 | Matriz de seguridad construida con ACL de Odoo 20, código fuente, pruebas nativas y ensayos locales de permiso, compañía, canal, OAuth y revocación. Se distinguen identidades y controles confirmados de efectos de configuración y pruebas fuera de cobertura. [INV-00.07](security/README.md) · [matriz JSON](security/matrix.json). |
| E30 | Seguimiento posterior de IAP, 2026-12-10: un intento stateful con contexto sintético finalizó en `ready`, sin alcanzar `waiting_confirmation` ni ejecutar escritura; tras el intento se leyó 9.8728. Una lectura ORM posterior por `iap.account.get_credits('odoo_ai')` devolvió 9.869, con una cuenta configurada, tres agentes base y cero usuarios/fuentes temporales. Frente a la primera lectura de 10.0, el delta agregado observado es 0.131; no es un coste por llamada. No se inició otra inferencia en esa consulta. [Traza y preflight IAP](dynamic/iap-native-turn.json) · [estado ORM](dynamic/iap-preflight.json). |
| E31 | El chat persistido de `inv00_lab` recibió una selección de herramienta por IAP real. Odoo mostró la vista previa y el operador de prueba confirmó una vez desde Shell. La herramienta devolvió éxito y otra conexión PostgreSQL verificó el cambio confirmado y el solicitante como autor. Dos rondas reales, registros retirados y webhook restaurado. Saldo 9.869 → 9.8626. [Traza](dynamic/iap-confirmed-turn.json). |
| E32 | En Docker se verificaron el acceso de Helpdesk al contexto del ticket similar, el contexto del borrador de Social, la revocación de compañía en un subagente y el aislamiento de adjuntos del invitado. La prueba revirtió los datos y retiró la base auxiliar. [Resultados](compatibility/follow-up.json). |
| E33 | Demo oficial Odoo Online `20.0+e`. La sesión web administrativa leyó cinco agentes en una instancia, el descubrimiento MCP y OAuth devolvió 200 y MCP rechazó una petición sin credencial con 401 en la comprobación de módulos. [Resultados](compatibility/follow-up.json). |
| E34 | INV-00.08 cruzó los puntos PI-01 a PI-24 con las trazas, inventarios y contratos oficiales de Odoo para ORM, API JSON-2, MCP y alojamiento. [Catálogo](integration/catalog.json) · [Fuentes y alcance](integration/README.md). |

## INV-00.06 — Herramientas y efectos

El catálogo cubre las 41 herramientas de la configuración de inv00_lab y
separa capacidades fuente que no están habilitadas. Por cada herramienta
identifica productor, lectura/escritura, estado de sesión/contexto/interfaz,
egress, confirmación, permisos/compañía y evidencia. E24 demuestra además una
diferencia relevante de ruta: el chat nativo puede pausar para confirmar
create_records/update_records, mientras que el despachador MCP los marca
potencialmente destructivos y pasa la confirmación como concedida. No se
ejecutó escritura vía MCP.

Las trazas de E15, E19, E10-E11 y E23 confirman categorías representativas de
escritura aprobada/rechazada, automatización, lectura MCP y efecto externo
diferido. No se atribuyen a todas las 41 herramientas. La escritura a un modelo
arbitrario puede desencadenar hooks y automatizaciones cuya lista depende de
su configuración; esa consecuencia se identifica como dependiente del modelo
y no se generaliza sin traza. Véase el [catálogo de efectos](effects/README.md).

**Decisión de investigación.** Mantener separados el mapa de configuración,
el recorrido de ejecución y la evidencia del efecto. Como alternativa se
consideró organizar todo el mapa alrededor de `_ai_tool_run`. Los casos de
campo IA, contexto, persistencia y SQL en E4 y E8 descartan esa equivalencia.
Este documento conserva los ADR anteriores como antecedentes de sus
experimentos.

## Compatibilidad y cuestiones abiertas

| Modalidad | Estado |
|---|---|
| Enterprise self-hosted en Docker | Observado para `20.0+e-20261202`. E1 a E3 verifican el entorno actual. E4 y E5 aportan ensayos históricos. E9 y E10 verifican descubrimiento y una lectura MCP autenticada en `inv00_lab` con URL explícita. E11 verifica OAuth por descubrimiento con un cliente prerregistrado y la URL anunciada ajustada al puerto publicado durante la prueba. |
| Odoo.sh | Build de referencia autenticado por SSH y ORM: Odoo 20.0, PostgreSQL 16.16 y saldo nativo de odoo_ai 0. Se registraron los módulos AI instalados. PostgreSQL/5432 no está publicado; el acceso por shell funciona. Faltan pruebas de otras bases/builds y combinaciones de canal/permisos. [Verificación por alojamiento](compatibility/README.md#u3--identidad-canales-y-alojamiento) · E26. |
| Odoo Online | Demo oficial `20.0+e`: sesión administrativa, consulta de agentes, inventario de módulos, descubrimiento OAuth/MCP y rechazo sin credencial. Falta una base privada de pruebas para validar su configuración, permisos y efectos. [Verificación por alojamiento](compatibility/README.md#u3--identidad-canales-y-alojamiento). |

| ID | Cuestión, impacto y condición de cierre | Responsable |
|---|---|---|
| U1 | E27 verificó recuperación y selección remota de lectura. E31 verificó un turno IAP con sesión persistida, confirmación y escritura comprobada por SQL. El último saldo fue 9.8626 frente a 10.0 iniciales. La atribución por llamada sigue sin telemetría y la base Odoo.sh comprobada tenía saldo cero. [Traza E31](dynamic/iap-confirmed-turn.json). | Investigación |
| U2 | Verificada en Docker para token directo, prerregistro, DCR y CIMD. E28 siguió un documento de cliente servido por HTTPS externo y completó descubrimiento, consentimiento, PKCE, lectura y revocación. La prueba usa un fixture, no un cliente público de producción. La limpieza de artefactos temporales está parcialmente bloqueada por la revisión automática de herramientas. [Verificación MCP](compatibility/README.md#u2--mcp-con-dcr-y-cimd). | Integración |
| U3 | E26 caracteriza Odoo.sh. E23 y E32 verifican combinaciones locales de canales y permisos. E33 comprueba la demo oficial de Odoo Online. Quedan fuera la ejecución autenticada de herramientas y la matriz de permisos en una base privada Online o en canales no disponibles en el build consultado. [Matriz de canales y alojamiento](compatibility/README.md#u3--identidad-canales-y-alojamiento). | Integración |
| U4 | Verificada para los escenarios locales de E23. Se correlacionaron resultados de herramienta con cambios parciales, reanudación diferida y entrega externa después del commit con resultados HTTP 200 y 503. Revalidar los contratos cuando cambie la compilación o se incorpore una integración externa real. [Matriz de atribución](compatibility/README.md#u4--atribución-empresarial). | Ingeniería |
