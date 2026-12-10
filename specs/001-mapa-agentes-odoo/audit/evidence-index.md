# Índice de evidencia para la auditoría

Los identificadores corresponden al [registro congelado](../research.md#evidencia-y-decisiones).
Las referencias de cada dimensión en [capacities.json](capacities.json)
apuntan a este índice. La clase indica la procedencia. Una dimensión
puede citar evidencia de distinto tipo como contexto, y su evaluación
explica el fragmento que respalda la afirmación. «Dinámica» solo indica que
hubo una observación en la ruta declarada. Algunos ensayos simulan el
proveedor o usan datos sintéticos.

| ID | Clase y fragmento relevante | Localizador |
|---|---|---|
| E1 | Dinámica. Versión HTTP del servicio local. | [Comprobación de entorno](../quickstart.md) |
| E2 | Dinámica. Captura de base y resolvedor. | [Snapshot](../inventory/snapshot.json) |
| E3 | Estática. Símbolos, rutas y huellas del núcleo. | [Contratos](../inventory/agent-contracts.md) · [Procedimiento](../quickstart.md) |
| E4 | Histórica. L0/L0.1, seis variantes y contraejemplos con proveedor simulado. | Registro histórico externo citado en el mapa. |
| E5 | Histórica. INV-01.01 y 52 pruebas, addon experimental y transporte simulado. | Registro histórico externo citado en el mapa. |
| E6 | Documental. Agentes, acciones nativas y MCP. | [Odoo AI](https://www.odoo.com/documentation/20.0/applications/productivity/ai.html) · [MCP](https://www.odoo.com/documentation/20.0/applications/productivity/ai/mcp_server.html) |
| E7 | Histórica. E02, comparador genérico, brazo nativo bloqueado e hipótesis no concluyente. | Resultados/ADR históricos externos citados en el mapa. |
| E8 | Histórica. L1/L2, límites de ORM y contraejemplo SQL. | Registros históricos externos citados en el mapa. |
| E9 | Dinámica. Puertos, URL anunciada y discovery. | [Procedimiento HTTP](../quickstart.md) |
| E10 | Dinámica. Lectura autenticada de 17 campos y HTTP 401 posterior. | [Procedimiento MCP](../quickstart.md) |
| E11 | Dinámica. Configuración de URL, consentimiento, PKCE, lectura y revocación. | [OAuth por descubrimiento](../quickstart.md#7-verificar-oauth-mediante-descubrimiento) |
| E12 | Dinámica negativa. Preflight anterior sin saldo y sin inferencia. | [Registro histórico](../research.md#evidencia-y-decisiones) |
| E13 | Dinámica. Permisos de grupo/compañía, invitado y subagente. Proveedor simulado donde intervino. | [Casos y método](../quickstart.md#9-verificar-identidad-y-permisos-locales) |
| E14 | Estática y configurada. Catálogo, huellas y reconciliación de estados. | [Inventario](../inventory/README.md) |
| E15 | Dinámica. Dos casos de confirmación, éxito/denegación por SQL y transporte simulado. | [Traza nativa](../dynamic/native-turn.json), selector `/cases`. |
| E16 | Estática y registrada. Campos, tablas, rutas, dependencias y declaraciones. | [Registro efectivo](../inventory/registry-contracts.json.gz) · [Grafo](../semantic/README.md) |
| E17 | Dinámica y estática. Registros web efectivos, contratos de salida y permisos por rol/registro. | [Registros web](../inventory/browser-registry.json) · [Permisos](../semantic/permission-validation.json) |
| E18 | Dinámica. Automatización y compañía revocada, con proveedor simulado. | [Traza](../dynamic/automation-turns.json), selector `/cases`. |
| E19 | Dinámica. Cron real con proveedor simulado, acción directa y campo IA. | [Worker](../dynamic/worker-cron.json) · [Vías directas](../dynamic/direct-paths.json) |
| E20 | Mixta. Capas de contexto, esquema SQL y rondas con transporte simulado. | [Mapa](../context/README.md) |
| E21 | Dinámica. Filtros y recuperación local con vectores sintéticos. | [Procedimiento](../context/README.md#ensayo-local-de-recuperación-sin-proveedor) |
| E22 | Dinámica. Embeddings reales E5, corpus sintético y dos consultas negativas. | [Ensayo](../context/retrieval-e5.md) |
| E23 | Dinámica. Suites de HTTP, revocación, webhook y canales. CIMD simulado en la suite. | [Resultados](../compatibility/http-results.txt) · [Auditoría de compatibilidad](../compatibility/README.md) |
| E24 | Estática/configurada para la población de 41 herramientas. Dinámica solo para los efectos enlazados de la muestra. | [Catálogo](../effects/README.md) · [Productores](../inventory/tool-outputs.json) |
| E25 | Dinámica negativa y documental. Preflight y catálogo público de IAP. | [Registro histórico](../research.md#evidencia-y-decisiones) |
| E26 | Dinámica de lectura. SSH/ORM y IAP 0 en Odoo.sh. | [Preflight](../dynamic/iap-preflight.json), selector `/odoosh_build_check`. |
| E27 | Dinámica. Embeddings, recuperación y lectura con IAP real. | [Traza](../dynamic/iap-native-turn.json), selectores `/setup` y `/model_interaction`. |
| E28 | Dinámica. Fixture CIMD por HTTPS externo. El transcript primario no forma parte del commit. | [Registro del resultado](../research.md#evidencia-y-decisiones) · [CIMD](../compatibility/README.md#u2--mcp-con-dcr-y-cimd) |
| E29 | Mixta. ACL y controles inspeccionados y pruebas acotadas reenlazadas. | [Matriz](../security/matrix.json) · [Informe](../security/README.md) |
| E30 | Dinámica negativa. Intento IAP sin confirmación y lectura de saldo. | [Traza](../dynamic/iap-native-turn.json), selector `/stateful_attempt`. |
| E31 | Dinámica. IAP real, confirmación única desde Shell y verificación SQL. | [Traza](../dynamic/iap-confirmed-turn.json), selectores `/method`, `/verification` y `/cleanup`. |
| E32 | Dinámica. Cuatro comprobaciones sintéticas de permisos y contexto en Docker. | [Seguimiento](../compatibility/follow-up.json), selector `/E32`. |
| E33 | Dinámica. Demo Online, lectura web y rechazo MCP sin credencial. | [Seguimiento](../compatibility/follow-up.json), selector `/E33`. |
| E34 | Documental y síntesis. Contratos y alcance de JSON-2 y extensibilidad. | [Catálogo y contratos](../integration/README.md) · [JSON-2](https://www.odoo.com/documentation/20.0/developer/reference/external_api.html) |

El índice diferencia los artefactos versionados de los antecedentes citados
fuera del repositorio. Los antecedentes no cuentan como reproducibles desde
un clon público por el solo hecho de conservar sus nombres.
