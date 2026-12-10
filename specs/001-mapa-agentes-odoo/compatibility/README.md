# INV-00 · Verificación de las cuestiones U1–U4

**Referencia** 2026-12-10, Odoo Enterprise `20.0+e-20261202` en Docker. Los ensayos locales usan datos sintéticos, un puerto HTTP de loopback y una base desechable. Se conservan las comprobaciones en el repositorio de investigación.

La suite nativa terminó con **23 pruebas, 0 fallos y 0 errores**. La suite ampliada, que incluyó cinco comprobaciones instrumentadas y diez nativas, terminó con **15 pruebas, 0 fallos y 0 errores**. Se corrigió el lector SQL de un ensayo para extraer el valor traducido del campo JSONB y se repitió la suite ampliada. La base de pruebas `inv00_audit_v3ozq26h` y su filestore se retiraron tras comprobar los resultados. [Extracto de resultados HTTP](http-results.txt).

## U1 · Inferencia IAP

En `inv00_lab`, `iap.account.get_credits('odoo_ai')` confirmó una cuenta y
**9.8626 créditos** en la última lectura del 2026-12-10. Con el saldo disponible
se verificaron embeddings IAP reales, recuperación de una fuente sintética y
selección remota de la herramienta de solo lectura `ai_tool_get_fields`.
El ensayo posterior E31 llegó a vista previa, confirmó una vez y verificó
el cambio de la categoría sintética desde una segunda conexión PostgreSQL.
La variación agregada desde la primera lectura de 10.0 fue 0.1374 créditos.
El saldo no aporta precio por llamada. No se compraron
créditos. La cuenta de Odoo.sh consultada separadamente tenía 0. [Preflight
IAP](../dynamic/iap-preflight.json) · [Traza nativa](../dynamic/iap-native-turn.json) ·
[Ensayo de recuperación local](../context/retrieval-e5.md).

## U2 · MCP con DCR y CIMD

Los ensayos ampliaron la lectura autenticada y el consentimiento ya verificados con el cliente prerregistrado. Se ejercitaron las rutas HTTP de descubrimiento, consentimiento, intercambio con PKCE S256, lectura de metadatos de moneda con `ai_tool_get_fields` y revocación del token.

| Variante | Validación de laboratorio |
|---|---|
| DCR | Con DCR habilitado, el discovery publicó el endpoint de registro, se registró un cliente público, se obtuvo el token, funcionó la lectura y el mismo token devolvió HTTP 401 tras revocarlo. La suite base comprobó también que deshabilitar DCR oculta el endpoint e impide el registro. |
| CIMD | Un cliente de prueba siguió el discovery y obtuvo el documento CIMD sintético desde un servidor HTTPS externo real. Se completaron consentimiento, PKCE, token, lectura MCP y revocación; una llamada posterior recibió HTTP 401. Se verificaron identificador, redirects y lista permitida. No se probó la interoperabilidad con un cliente CIMD público de producción. |

[Configuración oficial de los clientes MCP](https://www.odoo.com/documentation/20.0/applications/productivity/ai/mcp_server.html).

## U3 · Identidad, canales y alojamiento

Una prueba HTTP creó un turno autenticado con un usuario interno y la herramienta de actualización nativa. El callback con respuesta de modelo simulada dejó la sesión en `waiting_confirmation`. Se revocó el grupo de administrador de contactos y se confirmó por `/ai/resume_pending_interaction` con el mismo usuario. El resultado de la herramienta fue de fallo, el token de reanudación se consumió y la categoría conservó el valor inicial. Los ensayos previos de [compañías, subagentes, invitado y cron](../quickstart.md#9-verificar-identidad-y-permisos-locales) siguen delimitados a sus propios casos.

| Canal | Caso ejecutado en Docker |
|---|---|
| Visor de adjuntos | Contexto del compositor para el archivo seleccionado. |
| Transcripción | Selección del compositor, asociación al artefacto de grabación y reintento con transporte simulado. |
| Marketing Automation | Contexto inicial de una campaña en su compositor. |
| Website Builder | Contexto inicial y reanudación por el editor tras recuperación web simulada, incluida la identidad de un diseñador no administrador. |
| Live Chat y vista previa en Website | Callback con invitado original y rechazo de modelos inválidos o no incluidos en la vista previa. E32 comprobó también que el subagente invitado acepta el adjunto original y rechaza otro adjunto sintético. |
| Helpdesk | El usuario interno autorizado recibió el ticket similar en el contexto. Una persona interna sin permiso y una de portal no lo recibieron. Se usaron tickets y vectores sintéticos. |
| Social | La persona interna con permiso de Social pudo incorporar un borrador al contexto del compositor. No se creó ni se publicó un post. |
| Subagente | La sesión hija mantuvo usuario y compañía. La revocación de esa compañía antes de procesar el resultado produjo `AccessError`. |

E32 se ejecutó en una base auxiliar que se retiró al terminar. La prueba HTTP
previa de revocación cubre el grupo de contactos. Las comprobaciones de
compañía, invitado y adjuntos se limitan a los escenarios indicados.
[Resultados por canal](follow-up.json) · [Mapa de contexto](../context/README.md).

| Alojamiento | Compatibilidad y evidencia |
|---|---|
| Docker local | Se puede correlacionar el tráfico local, el registro de modelos, eventos de sesión y la base de datos. Se dispone de canales nativos y extensiones opcionales en una compilación identificada. |
| Odoo.sh | Se autenticó por SSH al build de referencia y se consultó su base mediante el shell ORM nativo. Odoo 20.0 y PostgreSQL 16.16 respondieron; `odoo_ai` devolvió 0 créditos. El puerto PostgreSQL/5432 no está publicado, por lo que la lectura se hizo por ORM. No se ejecutó inferencia, no se compraron créditos y no se probaron allí todos los canales ni otras bases/builds. Los módulos AI presentes se enumeran en el preflight. [Guía de ramas y SSH](https://www.odoo.com/documentation/20.0/administration/odoo_sh/getting_started/branches.html) · [Preflight](../dynamic/iap-preflight.json). |
| Odoo Online | La demo oficial `20.0+e` respondió con sesión administrativa. Se consultaron cinco agentes mediante el cliente web y se comprobó que la demo tenía AI, Helpdesk y MCP. El descubrimiento del recurso y del servidor OAuth respondió 200, con PKCE S256, alcance MCP y CIMD. MCP sin credencial respondió 401. Falta acceso a una base privada de pruebas para validar su catálogo efectivo, usuarios y efectos. [Resultados](follow-up.json) · [Odoo Online](https://www.odoo.com/documentation/20.0/administration/odoo_online.html). |

Para comparar alojamientos, registrar edición, versión y módulos, validar un inicio de sesión interno y otro de invitado donde proceda, ejecutar una lectura MCP y su revocación, reproducir un turno y un disparo programado con un efecto sintético. Relacionar las evidencias con el registro afectado usando las superficies disponibles en cada modalidad. La validación en ambas modalidades requiere acceso a sus bases de prueba.

## U4 · Atribución empresarial

| Caso | Resultado comprobado |
|---|---|
| Lote de chat con efecto parcial | Una acción escribió y devolvió éxito. Otra acción de código escribió y luego lanzó un error. El historial registró `success=false` para esa segunda acción, mientras la consulta SQL del ensayo observó ambos valores escritos en la transacción de la prueba. El estado de la herramienta por sí solo no permite inferir si hubo escritura. |
| Escritura MCP que falla en una actualización posterior | El caso nativo `TestMcpController.test_rollback_on_exception` conservó el nombre original después del error. Esa garantía se verificó para esta ruta y esta herramienta. |
| Reanudación diferida | La herramienta quedó esperando un resultado externo. La reanudación HTTP con un ID de llamada distinto no consumió el token ni cambió el registro. Registrar la señal sintética tampoco escribió por sí solo. La reanudación con el ID correcto consumió la espera y produjo el cambio. |
| Salida externa después del commit | Una acción webhook habilitada como herramienta se ejecutó contra un receptor HTTP en loopback. Antes de finalizar la transacción, el receptor seguía vacío y una conexión aparte conservaba el valor anterior. Con rollback no hubo HTTP y se conservó el valor anterior. Con commit y respuesta HTTP 200 hubo recepción y cambio de valor. Con commit y respuesta HTTP 503 hubo un intento rechazado, Odoo registró el fallo de entrega y el cambio en PostgreSQL se conservó. |

La atribución debe asociar el ID de sesión y llamada con el modelo, registro, operación y el valor observado en PostgreSQL. Cuando haya una espera, correlacionar además la señal externa y el punto de reanudación. Los contratos internos deben volver a comprobarse cuando cambie la compilación. Estos ensayos acotan los casos locales; un resultado parcial o diferido de una integración real requiere verificar los registros y el receptor de esa integración.

## Reproducir

Usar una base aislada nueva y sin datos de demostración, cuyo nombre empiece por `inv00_audit_`, con `ai`, `ai_agentic`, `ai_livechat`, `ai_mcp`, `ai_website`, `ai_website_livechat` y `ai_marketing_automation`. Mantener el puerto de pruebas dentro del contenedor y desactivar cron. Los cinco casos añadidos reutilizan las clases de prueba de Odoo, interceptando el transporte IAP y la descarga de CIMD.

- [Instrumento de pruebas HTTP](http_audit.py). Copiar al contenedor y ejecutarlo como punto de entrada de la CLI de Odoo. Pasar `-d <base_de_ensayo>`, `--http-interface=127.0.0.1`, un puerto de prueba libre, `--workers=0`, `--max-cron-threads=0`, `-u ai,ai_mcp` y `--stop-after-init`. Seleccionar los cinco métodos `test_inv00_*` por nombre mediante `--test-tags`. Las marcas `INV00_REVOCATION`, `INV00_PARTIAL`, `INV00_EXTERNAL`, `INV00_DCR` e `INV00_CIMD` identifican los resultados.
- [Instrumento de comprobación de webhook](webhook_audit.py). Pasarlo a Odoo Shell solo dentro de la base desechable. Abre un receptor local en un puerto dinámico y verifica las tres transacciones. El resultado `INV00_WEBHOOK` identifica estado HTTP y valor confirmado desde otra conexión.
