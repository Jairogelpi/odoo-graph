# INV-00.07 · Arquitectura de seguridad

**Referencia:** Odoo Enterprise 20.0+e-20261202, Docker, 2026-12-10.<br>
**Resultado:** matriz estructurada de identidades, controles, rutas, riesgos y límites en [matrix.json](matrix.json).

## Conclusión

En las rutas locales verificadas, Odoo mantiene la identidad del solicitante al
ejecutar herramientas de registro, restablece el entorno sin superusuario al
reanudar la inferencia y vuelve a comprobar los permisos del ORM. Se comprobaron
denegaciones por permiso de modelo, grupo, compañía y acceso al canal. La
confirmación interactiva funciona como pausa adicional de ciertas herramientas
de chat; no sustituye la autorización del ORM ni se aplica universalmente.

El límite de seguridad depende también de la configuración. Las acciones de
servidor publicadas como herramientas pueden obtener acceso por sus propios
grupos; MCP marca la confirmación como concedida; las automatizaciones pueden
ejecutar sin una persona en el turno; Live Chat expone rutas para visitantes; y
el contexto leído puede salir hacia Odoo AI, búsqueda web u otros servicios.
Estas rutas requieren controlar por separado quién configura la capacidad,
quién puede invocarla y qué permisos tiene la identidad efectiva.

## Matriz de identidades y controles

| Principal o ruta | Identidad efectiva | Controles verificados | Límite |
|---|---|---|---|
| Administrador de configuración | Usuario interno con grupo de sistema | CRUD de agente y recursos técnicos; usuarios internos tienen lectura en los modelos principales de agente. | La configuración de herramientas, grupos, fuentes y automatizaciones amplía lo que puede hacer el agente. |
| Usuario interno en chat | Usuario que inició el turno | ACL y reglas ORM del usuario; lectura del canal para ver parámetros de llamada; revalidación al ejecutar y al reanudar. | No se probó cada combinación de modelo, grupo y registro de todos los addons. |
| Usuario portal | Usuario portal | La prueba nativa denegó el endpoint de respuesta directa para portal. | No generalizar a cada controlador o integración opcional. |
| Usuario de automatización | Usuario y compañías guardados en el contexto de la ejecución | La reanudación restaura al usuario con su; una revocación de compañía bloqueó el callback antes de cambiar el registro. | Una acción concreta puede tener permisos propios y efectos configurados. |
| Subagente | Usuario y compañía del padre, con agente hijo permitido | El candidato no incluido en allowed_agent_ids fue rechazado; la sesión hija conservó usuario y compañía. | Cobertura de casos locales, no de toda configuración multiempresa. |
| Invitado de Live Chat | Usuario público más invitado y canal originales | Búsqueda sintética de contacto privado devolvió cero; la ruta fuerza el contexto de invitado y limita adjuntos reenviados al mensaje original. | Los endpoints tienen CORS abierto por diseño; límites de tasa y abuso no se midieron. |
| Cliente MCP OAuth | Usuario interno titular de la clave | Consentimiento de usuario, PKCE S256, alcance bearer mcp, autorización de acción/modelo y rechazo tras revocar la clave. | El alcance OAuth es general mcp; no se demostró un alcance distinto por herramienta. |
| Cliente MCP dinámico | Cliente público sin secreto | DCR está desactivado en la base; CIMD requiere URL HTTPS incluida en lista permitida y el identificador del documento debe coincidir con la URL. | Al habilitar DCR, el endpoint público crea clientes con sudo; tratar el interruptor y la lista como superficie administrativa. |

## Fronteras de autorización observadas

1. **Configuración.** En los archivos de acceso del núcleo, usuarios internos
   leen agentes, fuentes y habilidades; el grupo de sistema administra esos
   modelos y los embeddings. Las sesiones y sus eventos quedan en el grupo de
   sistema. La lectura de parámetros de herramientas delega al canal y exige
   usuario interno.
2. **Herramientas ORM.** Búsqueda, lectura agrupada, creación y actualización
   usan el entorno de ejecución, comprueban acceso de modelo y aplican ACL y
   restricciones del registro. Las escrituras de registro bajan explícitamente
   de sudo con sudo(False). El núcleo bloquea modelos internos de Odoo para
   operaciones generales; ai_agentic añade excepciones de lectura para
   metadatos y una herramienta dedicada para automatizaciones.
3. **Acciones de servidor.** MCP filtra las acciones por acceso ejecutable y
   grupo de la acción. Las pruebas nativas confirman que el grupo asignado a
   una acción puede autorizarla aunque falte permiso directo al modelo, y que
   pertenecer al grupo de usuario del modelo no basta si falta el grupo de la
   acción. Una acción personalizada debe auditarse como capacidad privilegiada
   configurada, no como una llamada ORM genérica.
4. **Reanudación.** El callback de inferencia verifica una firma HMAC ligada a
   solicitud y secreto de sesión. El callback de interacción comprueba canal,
   sesión, estado y token de un solo uso; al continuar, Odoo restaura usuario,
   invitado y contexto permitido con su=False y verifica que las compañías
   siguen autorizadas.
5. **MCP y OAuth.** El recurso usa autenticación bearer con alcance mcp. El
   consentimiento OAuth admite solo usuarios internos activos, valida redirect
   URI y PKCE S256, emite una clave con caducidad opcional y la revocación
   impide nuevas llamadas. Descubrimiento público divulga metadatos, no concede
   acceso a herramientas.
6. **Aislamiento de compañías.** La instantánea conserva solo IDs de compañía
   pertenecientes al usuario. Si se retira una compañía antes del callback, el
   proceso se detiene con AccessError y el registro conserva el valor previo.
7. **Fuentes y egress.** Los adjuntos binarios se restringen a usuarios internos
   en la comprobación de fuente; las fuentes URL se computan accesibles en esa
   capa. El contenido seleccionado, datos del usuario y compañías activas
   pueden formar parte del contexto enviado al proveedor. La autorización del
   registro no constituye una política de minimización ni de retención del
   proveedor.

## Riesgos y tratamiento

| Prioridad | Superficie | Implicación | Control recomendado para futuras integraciones |
|---|---|---|---|
| Alta | Herramientas MCP con escritura | El despachador entrega confirmación concedida. Un token válido puede invocar las herramientas mutadoras que estén habilitadas y accesibles al titular. | Exponer solo herramientas necesarias; usar usuario dedicado de mínimo privilegio; limitar duración y revocar credenciales. |
| Alta | Acciones de servidor personalizadas | Grupos de acción pueden ampliar el acceso observable por modelo; el código de la acción define efectos no cubiertos por el permiso de lectura/escritura genérico. | Revisar código, grupos, modelo asociado, flags AI/MCP y efectos antes de publicar cada acción. |
| Alta | Datos enviados a modelos y servicios externos | Lecturas, adjuntos, RAG, web search e imágenes pueden salir de PostgreSQL; un rollback local no revierte la transmisión externa. | Clasificar y minimizar contexto; validar contrato, residencia y retención del proveedor por despliegue. |
| Media-alta | Automatizaciones | Auto-confirmación y cron pueden producir escrituras sin una persona presente en ese turno. | Revisar propietario, usuario ejecutor, dominio, disparador, compañía, herramientas y límites de la automatización. |
| Media-alta | Live Chat de invitados | Los endpoints de inicio y reanudación son públicos/guest y CORS admite cualquier origen. | Conservar validación de token/canal/adjuntos, medir rate limiting y abuso en la configuración desplegada. |
| Media | Fuentes URL | La comprobación de acceso de la fuente URL devuelve verdadero; la respuesta puede entrar en el prompt de un agente accesible desde un canal público. | No adjuntar a agentes expuestos contenido URL sensible sin ensayar la combinación concreta de fuente, canal y visitante. |
| Media | DCR y CIMD | El registro DCR público crea el objeto cliente con sudo cuando se habilita; el cliente CIMD provoca una descarga HTTPS. | Mantener DCR desactivado salvo necesidad; aprobar URLs CIMD específicas y conservar controles de red. |
| Media | Credenciales del laboratorio | Los tokens y claves OAuth permiten operar con los permisos de su titular. | Usar expiración mínima, revocación verificada y credenciales separadas por propósito; no copiar secretos a informes. |

Las prioridades describen impacto potencial de la superficie y no son una
clasificación de vulnerabilidad confirmada. No se encontró una prueba de
explotación en estas comprobaciones.

## Evidencia y cobertura

- E13, E17, E18 y E19: acceso ORM, revocación, compañía, subagentes, visitante
  y automatización en los escenarios locales descritos.
- E23: suites locales de revocación, canales, transacciones y salidas.
- E26: lectura autenticada por SSH de la base Odoo.sh y su saldo IAP.
- E28: descubrimiento OAuth y documento CIMD sintético servido realmente por
  HTTPS externo, con consentimiento, PKCE, lectura y revocación.
- E29: archivos ACL, rutas, métodos y pruebas nativas de Odoo 20 usados para
  construir la matriz.
- E31: IAP real con vista previa, confirmación única y escritura atribuida al
  solicitante mediante PostgreSQL.
- E32 y E33: permisos de Helpdesk y del subagente invitado, revocación de
  compañía y descubrimiento OAuth/MCP en la demo oficial de Odoo Online.

El análisis es una caracterización de arquitectura y no un pentest. No cubre
las reglas y rutas de los 1.634 addons inventariados en ejecución, acciones
personalizadas configuradas por clientes, ataques de prompt injection,
fuzzing, carreras de revocación, límites de tasa, política del proveedor,
una base privada de Odoo Online ni todas las combinaciones de canales y permisos. Odoo.sh se
inspeccionó por SSH/ORM, pero sus canales opcionales no se instalaron ni
ensayaron en la base remota consultada. No se modificaron datos empresariales
de producción; los registros sintéticos de prueba se revirtieron. La matriz
distingue estos límites de los controles verificados.

## Fuentes de referencia

- [Seguridad del backend de Odoo 20](https://www.odoo.com/documentation/20.0/developer/reference/backend/security.html): ACL, reglas de registro, `sudo()` y evaluación de permisos.
- [Tutorial para restringir el acceso a datos](https://www.odoo.com/documentation/20.0/developer/tutorials/restrict_data_access.html): grupos, ACL y reglas.
- [Servidor MCP de Odoo 20](https://www.odoo.com/documentation/20.0/applications/productivity/ai/mcp_server.html): autenticación y configuración de clientes.

Las conclusiones sobre identidad y flujo de ejecución se derivan principalmente
del código de la compilación local y de las pruebas enumeradas en E13, E17,
E18, E23 y E29. La documentación oficial describe contratos generales; no
demuestra por sí sola el comportamiento de esta instalación.
