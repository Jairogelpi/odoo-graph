# INV-00.03 · Arquitectura semántica

El [grafo consultable](graph.json) contiene **3.034 nodos y 5.717 relaciones**
para Odoo Enterprise `20.0+e-20261202`. Reúne dependencias de los **1.634
addons**, relaciones del registro en los modelos vinculados a agentes,
configuración de `inv00_lab` y observaciones de los ensayos. El grafo permite
consultar el contexto sin requerir un servicio de almacenamiento adicional.

## Evidencia del grafo

| Clase | Origen | Qué demuestra |
|---|---|---|
| `declared` | Manifiestos o rutas descritas en el [mapa de integración](../research.md). | Dependencias y puntos previstos en el código. |
| `registered` | [Registro efectivo](../inventory/registry-contracts.json.gz) y resultados de métodos nativos de catálogo. | Modelos, relaciones, rutas y herramientas por defecto disponibles en el contexto consultado. |
| `configured` | [Exportación de configuración](configuration.json) de `inv00_lab`. | Agentes, habilidades, asistentes de interfaz, reglas declaradas, esquemas de entrada de herramientas y exposición MCP. |
| `observed` | [Traza nativa](../dynamic/native-turn.json), [prueba MCP](../quickstart.md#7-verificar-oauth-mediante-descubrimiento), [registro web](../inventory/browser-registry.json) y [prueba de permisos](permission-validation.json). | Identidad, llamada, lectura, escritura, denegación y extensiones web observadas en los contextos comprobados. Los ensayos de chat usan respuestas simuladas. |

Cada nodo tiene tipo, identidad, compilación y procedencia. Los registros con
ID externo usan ese identificador. Los demás usan el nombre de la base, el
modelo y el ID de registro. Cada relación incluye su tipo, compilación y
una referencia a su evidencia. Los fragmentos después de `#` en la evidencia
JSON identifican entradas dentro de los archivos.

La configuración real y los casos sintéticos se conservan como nodos distintos.
Así, el cambio confirmado queda asociado a la herramienta y al modelo
`res.partner.category` en la ejecución de laboratorio. El modelo técnico de
una acción y sus reglas de acceso permiten localizar contratos y controles. La
capacidad de modificar un registro depende del usuario, la compañía, los
argumentos y las comprobaciones en la ejecución.

## Consultas verificadas

Ejecutar desde la raíz de Odoograph:

```powershell
$graph = 'specs/001-mapa-agentes-odoo/semantic/graph.py'
python $graph summary
python $graph agent ai.ai_default_agent
python $graph neighbors tool:ai.ir_actions_server_update_records
python $graph trace confirmed
python $graph trace permission_revoked
python $graph trace mcp-oauth-read
python $graph neighbors client-extension:internal_webclient:services:aiChatLauncher
```

Consulta en Odoo de permisos efectivos para IDs de la base de referencia:

```powershell
python $graph permissions --user-id ID_USUARIO --model res.currency --record-id ID_REGISTRO --company-id ID_COMPANIA --operation read
```

Sustituir los tres identificadores por enteros de `inv00_lab`. La consulta
usa `check_access` sobre el registro con ese usuario y compañía, sin
`sudo` en la comprobación. Devuelve si el ORM permite la operación.
Como control sobre datos de referencia, el usuario 8 obtuvo
`orm_access_granted` al leer `res.currency` 1 en la compañía 2.
Las validaciones propias de la herramienta y los cambios de permiso
posteriores a la consulta se evalúan en cada ejecución. El control
sintético se puede repetir con `python $graph validate-access`. Observó
escritura permitida antes de retirar un grupo y denegada con el mismo
usuario y registro después. La comprobación no escribió en el registro.

El comando `neighbors` también permite acceder a la forma de salida
indexada para cada herramienta y a las dependencias de servicio observadas
en los dos contextos web.

- `agent ai.ai_default_agent` devuelve **13 configuraciones de entrada,
  9 habilidades y 32 herramientas distintas** entre las asociadas por
  habilidad y las devueltas por el catálogo por defecto. Las habilidades
  aún deben cargarse cuando aplique. La identidad efectiva se resuelve en
  la invocación.
- `trace confirmed` enlaza fuente, solicitante, herramienta y efecto
  verificado. `trace permission_revoked` muestra el rechazo y conserva los
  valores antes y después. Los dos casos se revirtieron al terminar.
- `trace mcp-oauth-read` muestra al usuario titular del token y la lectura
  de metadatos de `res.currency`, sin sesión nativa de chat.
- La captura de `inv00_lab` no encontró reglas `base.automation` vinculadas
  a un agente. Las 13 entradas anteriores son reglas de interfaz `ai.composer`.
  La [prueba de automatización](../quickstart.md#9-verificar-identidad-y-permisos-locales)
  se ejecutó en una base y una configuración temporales.

## Regenerar

Actualizar primero el [inventario](../inventory/README.md#reproducir). La
exportación siguiente lee metadatos y configuración en Odoo Shell. Omite
credenciales, prompts, contenido de las fuentes y datos empresariales.

```powershell
$dir = 'specs/001-mapa-agentes-odoo/semantic'
$out = Get-Content -Raw -Encoding utf8 "$dir/collect_configuration.py" |
  docker exec -i odoo20_app python3 /opt/odoo/setup/odoo shell -c /etc/odoo/odoo.conf -d inv00_lab --no-http --log-level=error
if ($LASTEXITCODE -ne 0) { throw 'Falló la lectura de configuración' }
$result = @($out | Where-Object { $_ -like 'INV00_SEMANTIC_CONFIG=*' })
if ($result.Count -ne 1) { throw 'Falta la evidencia de configuración' }
$result[0].Substring('INV00_SEMANTIC_CONFIG='.Length) |
  Set-Content -Encoding utf8 "$dir/configuration.json"
python "$dir/graph.py" build
```

La validación comprobó IDs únicos, relaciones sin extremos ausentes,
referencias a artefactos existentes y resultados coherentes en las consultas
de agente, confirmación, revocación y MCP. El grafo representa esta captura.
Su actualización se obtiene regenerándolo con la configuración vigente.
