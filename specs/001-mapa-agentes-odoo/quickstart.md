# Reproducción de las comprobaciones · INV-00

Ejecutar desde la raíz de Odoograph con PowerShell y los contenedores
`odoo20_app` y `odoo20_db` ya activos. La base `inv00_lab` debe existir.
Los pasos consultan el servicio o su entorno y no llaman a proveedores de IA.

## 1. Confirmar la compilación del servicio

```powershell
$body = '{"jsonrpc":"2.0","method":"call","params":{},"id":1}'
$odoo = Invoke-RestMethod 'http://localhost:8070/web/webclient/version_info' `
  -Method Post -ContentType 'application/json' -Body $body
$odoo.result.server_version
```

Resultado del 2026-12-10: `20.0+e-20261202`.

## 2. Confirmar los módulos y modelos de la base de laboratorio

```powershell
$consulta = @'
BEGIN READ ONLY;
SELECT current_database(), current_setting('server_version');
SELECT name, latest_version FROM ir_module_module
 WHERE state = 'installed' AND (name LIKE 'ai%' OR name = 'inv00_lab')
 ORDER BY name;
SELECT model FROM ir_model
 WHERE model LIKE 'ai.%' OR model IN
 ('ir.actions.server','base.automation','discuss.channel','ir.access',
  'oauth.client','oauth.authorization.code')
 ORDER BY model;
SELECT model, name FROM ir_model_fields WHERE
 (model = 'ai.agent' AND name IN ('skill_ids','sources_ids','allowed_agent_ids'))
 OR (model = 'ai.session' AND name IN
 ('event_ids','auto_confirm','parent_session_id','loop_state','pending_tool_call'))
 OR (model = 'ir.actions.server' AND name IN ('use_in_ai','use_in_mcp','ai_tool_schema'))
 ORDER BY model, name;
ROLLBACK;
'@
$consulta | docker exec -i odoo20_db sh -c 'psql -X -v ON_ERROR_STOP=1 -At -U "$POSTGRES_USER" -d inv00_lab'
```

Resultado del 2026-12-10: PostgreSQL 17.12 en `inv00_lab`. Versiones instaladas
`20.0.1.0` para `ai`, `ai_agentic`, `ai_mcp` y `ai_artifact`,
y `20.0.0.1` para `ai_fields` y `ai_server_actions`. Se observaron
`ai.agent`, `ai.skill`, `ai.session`, `ai.session.event`, `ai.agent.source`,
`ai.embedding`, `ai.automation.trigger`, `ai.mcp.request.dispatcher`, `ir.access`
y los dos modelos OAuth indicados. `inv00_lab` contiene un módulo de laboratorio
preexistente. Su presencia se registra separada del código nativo.

## 3. Contrastar código e historial

```powershell
docker exec odoo20_app sh -c 'cd /opt/odoo/odoo/addons && sha256sum ai/models/ai_session.py ai/controllers/thread.py ai/utils/ai_utils.py iap/tools/iap_tools.py'
docker exec odoo20_app sh -c 'cd /opt/odoo/odoo/addons && grep -nE "def (_submit_agent_request|_advance_tool_batch|_get_direct_response|_ai_tool_run|_mcp_tools_call|_fill_ai_field)" ai/models/ai_session.py ai/models/ir_actions_server.py ai_mcp/models/ai_mcp_request_dispatcher.py ai_fields/models/models.py'
```

Resultado del 2026-12-10: las cuatro sumas coinciden con el [registro histórico
de INV-01.01](../../../proyecto_odoo/INV-01.01_trabajo/evidencias/core_sin_modificar.txt).
Los seis símbolos se localizan en el código. Los ensayos históricos citados en
el [mapa](research.md) se conservaron y se revisaron sin volver a ejecutarlos.

## 4. Confirmar el descubrimiento MCP y OAuth

```powershell
$baseUrl = 'http://localhost:8070'
$login = Invoke-WebRequest "$baseUrl/web/login?db=inv00_lab" -SessionVariable inv00Probe -SkipHttpErrorCheck
$resource = Invoke-WebRequest "$baseUrl/.well-known/oauth-protected-resource/mcp" -WebSession $inv00Probe -SkipHttpErrorCheck
$oauth = Invoke-WebRequest "$baseUrl/.well-known/oauth-authorization-server/oauth/mcp" -WebSession $inv00Probe -SkipHttpErrorCheck
$login.StatusCode, $resource.StatusCode, $oauth.StatusCode
$resource.Content | ConvertFrom-Json | Select-Object resource, authorization_servers
$oauth.Content | ConvertFrom-Json | Select-Object issuer, scopes_supported
```

Resultado del 2026-12-10: los tres pasos devolvieron `200`. El recurso
anunciado es `http://localhost:8069/mcp`, y el emisor es
`http://localhost:8069/oauth/mcp`, con ámbito `mcp`. Se consultó el puerto
`8070`. Antes de seleccionar la base mediante la página de acceso, la
consulta directa del recurso con `?db=inv00_lab` devolvió `404`. La prueba
con URL explícita se documenta en el paso 6.

## 5. Explicar el puerto anunciado

```powershell
docker port odoo20_app 8069/tcp
$consulta = @'
BEGIN READ ONLY;
SELECT key, value FROM ir_config_parameter WHERE key = 'web.base.url';
ROLLBACK;
'@
$consulta | docker exec -i odoo20_db sh -c 'psql -X -v ON_ERROR_STOP=1 -At -U "$POSTGRES_USER" -d inv00_lab'
docker exec odoo20_app sh -c 'grep -A 1 "^def oauth_base_url" /opt/odoo/odoo/addons/ai_mcp/utils/oauth_utils.py'
```

Docker devolvió `0.0.0.0:8070` y `[::]:8070` para el puerto interno `8069/tcp`.
La base devolvió `web.base.url|http://localhost:8069`. El controlador obtiene
la URL anunciada a través de `oauth_base_url`, que lee ese parámetro. Las
pruebas TCP del host dieron `False` en `8069` y `True` en `8070`. La
configuración de la base se conservó.

## 6. Repetir la lectura MCP autenticada

En el ensayo se emitió desde Odoo Shell una credencial temporal de diez minutos
para `inv00_no_account` en `inv00_lab`, mediante
`res.users.apikeys._generate('mcp', etiqueta, vencimiento, readonly=True)`
bajo el entorno de ese usuario. Se revocó al terminar. Mantener la credencial
fuera de archivos y salidas.

Seleccionar la base con la sesión HTTP del paso 4. Enviar cada solicitud
JSON-RPC 2.0 por `POST http://localhost:8070/mcp` con
`Content-Type: application/json`. Para las tres peticiones autenticadas usar
la credencial como `Authorization: Bearer`.

| Petición | Parámetros | Evidencia observada el 2026-12-10 |
|---|---|---|
| `initialize` sin credencial | `protocolVersion: 2025-11-25`, capacidades vacías y nombre y versión de cliente | HTTP 401. |
| `initialize` autenticado | Mismos parámetros | HTTP 200. Servidor Odoo 1.0.0 y protocolo `2025-11-25`. |
| `tools/list` | Objeto vacío | HTTP 200. Siete herramientas. `ai_tool_get_fields` anunció `readOnlyHint=true` y `destructiveHint=false`. |
| `tools/call` | `{"name":"ai_tool_get_fields","arguments":{"model_name":"res.currency","include_description":false}}` | HTTP 200, `isError=false`. 17 campos en los metadatos. `name` es de tipo `char`. |
| `initialize` después de revocar | Mismos parámetros y credencial revocada | HTTP 401. El recuento en `res_users_apikeys` para la etiqueta de esta prueba fue cero. |

El ensayo verificó Bearer y una operación de solo lectura con la URL publicada
indicada explícitamente. El flujo OAuth se verificó por separado en el paso 7.

## 7. Verificar OAuth mediante descubrimiento

El 2026-12-10, un cliente HTTP de prueba recorrió el flujo de autorización
en `inv00_lab`. Se prerregistró un cliente público con un callback local en
`127.0.0.1` y se creó un usuario interno temporal. Se conservó DCR desactivado.
Durante el ensayo, solo en esa base, `web.base.url` pasó de
`http://localhost:8069` a `http://localhost:8070` para que las URLs anunciadas
coincidieran con la publicación de Docker.

| Paso de reproducción | Resultado observado |
|---|---|
| Seleccionar `inv00_lab`. Llamar a MCP sin token. Abrir la URL de `resource_metadata` del encabezado `WWW-Authenticate` y seguir el emisor anunciado hasta sus metadatos de autorización. | MCP respondió HTTP 401. El recurso protegido y el emisor respondieron HTTP 200 y anunciaron URLs en `8070`. Los metadatos declararon `authorization_code`, `S256` y el ámbito `mcp`. |
| Autenticar al usuario temporal. Abrir el endpoint de autorización anunciado con un `state` aleatorio y un desafío PKCE S256. Enviar el formulario nativo de consentimiento con el token CSRF y la vigencia de un día. | Inicio de sesión y autorización HTTP 200. Consentimiento HTTP 303. El callback local respondió HTTP 200 y recibió el código. El cliente comprobó que `state` y `iss` coincidían. |
| Canjear el código en el endpoint de token anunciado, con el verificador PKCE y el URI del callback. Repetir el canje del mismo código. | El primer canje devolvió HTTP 200, Bearer de ámbito `mcp` y `Cache-Control: no-store`. El segundo devolvió HTTP 400 `invalid_grant`. |
| Usar el token en el recurso anunciado. Enviar `initialize`, `notifications/initialized`, `tools/list` y el mismo `tools/call` de solo lectura del paso 6. | Inicialización HTTP 200 con protocolo `2025-11-25` y notificación HTTP 202. Catálogo HTTP 200 con siete herramientas. Lectura HTTP 200, `isError=false`, 17 campos de `res.currency`, incluido `name` de tipo `char`. |
| Revocar el token mediante el endpoint anunciado y repetir `initialize` con el token revocado. | Revocación HTTP 200 y rechazo posterior HTTP 401. |
| Retirar el cliente, el usuario y el contacto temporales. Comprobar que tampoco queden códigos ni credenciales de este ensayo. Restaurar `web.base.url`. | Cero registros temporales. DCR seguía desactivado y `web.base.url` volvió a `http://localhost:8069`. |

El ensayo valida un cliente HTTP prerregistrado en Docker local. La configuración
restaurada vuelve a publicar metadatos con el puerto `8069`. Para reproducir
el éxito del descubrimiento debe anunciarse una URL alcanzable por el cliente.
[Documentación del servidor MCP en Odoo 20](https://www.odoo.com/documentation/20.0/es/applications/productivity/ai/mcp_server.html)

## 8. Comprobar la disponibilidad de IAP

En `odoo shell` para `inv00_lab`, comprobar la cuenta y el saldo mediante
el ORM. La consulta evita imprimir el token, si existe.

```python
accounts = env["iap.account"].sudo()
print(accounts.search_count([("service_name", "=", "odoo_ai")]))
print(accounts.get_credits("odoo_ai"))
env.cr.rollback()
```

Resultado del 2026-12-10: la cuenta de `inv00_lab` existe y la última llamada
ORM a `get_credits('odoo_ai')` devolvió **9.8626 créditos**. Las lecturas
históricas de ambas bases que devolvieron cero corresponden al preflight
anterior a la aparición de créditos y se conservan como E12/E25. Con saldo
disponible se ejecutaron embeddings y recuperación IAP sobre contenido
sintético; el modelo remoto eligió `ai_tool_get_fields` y Odoo completó una
lectura citada. El ensayo E31 llegó a confirmación, ejecutó una escritura sintética y
verificó el efecto desde otra conexión PostgreSQL. El delta agregado desde
la primera lectura de 10.0 fue 0.1374 créditos, sin medición por petición. No se
compraron créditos ni se cambiaron datos empresariales. [Traza](dynamic/iap-native-turn.json) ·
[preflight y saldo](dynamic/iap-preflight.json).
[IA e IAP en Odoo 20](https://www.odoo.com/documentation/20.0/applications/productivity/ai.html)

## 9. Verificar identidad y permisos locales

Se creó `inv00_routes_20261210` con los módulos nativos `ai`, `ai_agentic`
y `ai_livechat` y sin datos de demostración. La base histórica se retiró.
Para repetir las pruebas, ejecutar el comando en una base nueva de laboratorio
y mantener el puerto de pruebas dentro del contenedor. [Auditoría posterior U1–U4](compatibility/README.md).

```powershell
$tags = '/ai:TestAISession.test_subsession_depth_limit,/ai:TestAISession.test_subsession_depth_limit_through_skill,/ai:TestAISession.test_active_session_limit,/ai:TestAISession.test_tool_confirmation_request,/ai:TestAISession.test_webhook_user_relation_write,/ai_livechat:TestAILivechatCors.test_cors_start_and_callback_as_guest,/ai_agentic:TestAIAgent.test_agent_model_access'
docker exec odoo20_app python3 /opt/odoo/setup/odoo -c /etc/odoo/odoo.conf `
  -d inv00_routes_fresh --db-filter=^inv00_routes_fresh$ --http-interface=127.0.0.1 `
  --http-port=18081 --workers=0 --max-cron-threads=0 --without-demo=all `
  -i ai,ai_agentic,ai_livechat --test-tags $tags --stop-after-init
```

Resultado del 2026-12-10 en `inv00_routes_20261210`: **7 pruebas, 0 fallos,
0 errores**. El log de la ejecución está en
`/tmp/inv00_routes_20261210.native.log` dentro de `odoo20_app`. La prueba
CORS ejercitó el callback HTTP y restauró el usuario público y el invitado
originales. La prueba de confirmación cubrió también la solicitud delegada
y la reanudación del padre y del hijo. Se usaron respuestas simuladas.

Las siguientes comprobaciones adicionales utilizaron Odoo Shell sobre la
misma base, registros sintéticos y una transacción revertida por caso. En
los casos que preparaban un turno se sustituyó la conexión IAP y no se
confirmó la transacción, lo que evitó invocar el transporte post-commit.

| Comprobación | Método y resultado |
|---|---|
| Permiso revocado después de la vista previa | Crear dos categorías de contacto y un usuario interno con permiso de administrador de contactos. Ejecutar `ai.tool._ai_tool_update_records` con confirmación desactivada. Verificar que la vista previa no escribe y que confirmar con el permiso activo sí cambia la primera categoría. Repetir la vista previa para la segunda, retirar el grupo y confirmar. Odoo devolvió `AccessError` y el segundo nombre no cambió. |
| Compañía revocada durante una automatización | Crear dos compañías, un usuario con acceso a ambas, una regla `base.automation` con agente y un contacto en B. Ejecutar la acción de servidor de la regla como ese usuario bajo B. Verificar que `ai.session` captura al usuario y B, con `auto_confirm=True`, y que `_get_completion_env` restaura ese usuario y B sin `sudo`. Retirar B del usuario y pasar un resultado simulado al método `_process_completion_result` con el contexto guardado. Odoo devolvió `AccessError` antes de procesar el callback y el contacto no cambió. Este caso ejercita la acción de la regla, sin disparo real por cron. |
| Usuario y compañía del subagente | Crear padre y dos agentes candidatos. Autorizar uno mediante `allowed_agent_ids`. Invocar `_ai_tool_start_session` con el entorno del usuario y compañía B. El agente excluido devolvió `UserError`. La sesión hija autorizada quedó vinculada al padre y su entorno de completado conservó usuario y compañía B sin `sudo`. |
| Permiso de lectura del invitado | Crear un contacto privado sintético y un invitado. Llamar a `ai.tool._ai_tool_search` con el mismo criterio exacto primero como usuario interno y luego con el usuario público y el invitado en el contexto. El interno vio el contacto y el invitado obtuvo cero coincidencias. Fue una comprobación separada del callback HTTP de Live Chat. |

Odoo.sh se inspeccionó por SSH y ORM en el build de referencia: Odoo 20.0,
PostgreSQL 16.16 y saldo `odoo_ai` 0. No se ejecutaron allí rutas de agente.
En Odoo Online se comprobó la demo oficial 20.0+e. Se verificaron la lectura
de agentes con sesión web y el descubrimiento MCP y OAuth. La verificación
de permisos y ejecuciones de un entorno privado requiere acceso a una base
de pruebas de esa modalidad. [Resultados](compatibility/follow-up.json).
[Live Chat nativo de Odoo 20](https://www.odoo.com/documentation/20.0/applications/productivity/ai/live-chat.html)
