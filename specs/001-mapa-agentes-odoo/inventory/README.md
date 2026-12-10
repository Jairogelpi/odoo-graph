# INV-00.01 e INV-00.02 · Instalación de referencia y catálogo de addons

## INV-00.01 · Entorno de referencia

Captura del **2026-12-10** sobre la base de laboratorio `inv00_lab`.
La respuesta HTTP `/web/webclient/version_info` identificó la compilación
**Odoo Enterprise `20.0+e-20261202`**. El proceso del contenedor ejecuta
Python **3.12.3** sobre Ubuntu **24.04.5 LTS**. PostgreSQL es **17.12**,
con `vector` **0.8.7** y `pg_trgm` **1.6**.

| Capa | Configuración observada |
|---|---|
| Odoo | Contenedor `odoo20_app`, imagen local `local/odoo20-enterprise:latest`, ID `sha256:ddfc1d0a10cf1edf514110704e889eeddf14071c80055152fe8d909492a3679d`. Dos workers y un hilo de cron configurado. |
| PostgreSQL | Contenedor `odoo20_db`, imagen `pgvector/pgvector:pg17`, ID `sha256:b513c48566e4777cd3370451400000c78eda6a08131d68f4c31d4a76f27bd8fd`. |
| Red local | HTTP host `8070` → contenedor `8069`. PostgreSQL host `127.0.0.1:5440` → contenedor `5432`. |
| Código y persistencia | `/opt/odoo` y `/etc/odoo` montados de solo lectura. `/mnt/extra-addons` y `/var/lib/odoo` tienen escritura. El recolector consulta el código y los metadatos de la base. |
| Condiciones experimentales | `inv00_lab` contiene módulos y datos de laboratorio preexistentes. Las pruebas adicionales de rutas se ejecutaron en `inv00_routes_20261210`, con un conjunto distinto de módulos. No se generaliza su estado de instalación a `inv00_lab`. |

El [snapshot](snapshot.json) contiene las rutas efectivas de
`odoo.addons.__path__`, el recuento de modelos del registro y los estados de
la base. El [catálogo](addons.jsonl) fija los módulos observados y sus
dependencias. Las [pruebas de rutas](../quickstart.md#9-verificar-identidad-y-permisos-locales)
documentan por separado el entorno en que se ejecutaron.

| Estado en `inv00_lab` | Addons |
|---|---:|
| Instalados | 173 |
| Desinstalados | 1.443 |
| Marcados como no instalables | 1 |
| Con código disponible y sin registro en la base | 17 |
| **Total** | **1.634** |

Odoo resolvió los **1.634** nombres. El volumen de Odoo aporta **1.615** y
`/mnt/extra-addons` aporta **19**. Entre esos 19, `inv00_lab` está instalado,
`decision_lab` está registrado como desinstalado y los otros 17 aún no
figuran en la base. El único estado `uninstallable` corresponde a
`iot_drivers`. Se observaron **686** modelos en el registro activo y otros
tantos registros en `ir_model`.

## INV-00.02 · Inventario estructural

El catálogo es la unión de `ir_module_module`, las carpetas con
`__manifest__.py` en las raíces efectivas y los resultados del resolvedor de
Odoo. Un addon puede tener código sin figurar todavía en la base. El estado
`db: null` conserva esa situación, mientras que `uninstalled` es un
estado registrado. El nombre técnico `addon` enlaza ambos archivos.

| Archivo | Qué contiene |
|---|---|
| [addons.jsonl](addons.jsonl) | Una fila por addon. Estado, versión registrada, ruta efectiva y alternativas, datos y dependencias del manifiesto, módulos requeridos ausentes, huella SHA-256 del manifiesto y resumen de análisis. |
| [structure.jsonl.gz](structure.jsonl.gz) | Una fila por addon con código. Archivos y líneas de clases, modelos, herencia, campos con opciones y destinos declarados, métodos con parámetros y anotaciones, decoradores, rutas HTTP y esquemas JSON de herramientas. También incluye registros y candidatos de dependencias de servicios JavaScript, parches, IDs XML y archivos de acceso. |
| [registry-contracts.json.gz](registry-contracts.json.gz) | Registro activo: 686 modelos, 4.436 campos relacionales y 462 reglas HTTP. Incluye contribuciones de addons a las clases, destinos de campos, método, autenticación y alcance Bearer de las rutas cuando constan. |
| [browser-registry.json](browser-registry.json) | Registro efectivo del navegador en el acceso público y el cliente web interno. Contiene las claves registradas y las dependencias de servicio observadas. |
| [tool-outputs.json](tool-outputs.json) | Trazado de los productores de salida de las 41 herramientas configuradas, sin ejecutar las acciones. |
| [snapshot.json](snapshot.json) | Reconciliación de estados, fuentes, divergencias por nombre y recuentos de análisis. |
| [collect_inventory.py](collect_inventory.py) | Recolector reproducible para Odoo Shell. Lee y analiza el código como texto sin importar los addons desinstalados. |

La extracción procesó **20.244** archivos Python, **12.893** XML, **10.685**
JavaScript y **542** CSV de acceso. Indexó **8.978** clases con metadatos de
modelo o herencia, **98.357** declaraciones de método, **1.508** decoradores
de ruta y **3.463** altas literales en registros de JavaScript. Son recuentos
de declaraciones, que pueden incluir extensiones repetidas y código de pruebas.

La extracción ampliada identificó **8.890 campos con un destino declarado**,
**66 esquemas JSON de entrada** en acciones, **131 registros literales de
servicios JavaScript** y **99 declaraciones candidatas de dependencias de
servicio**. Las firmas de salida se conservan cuando están anotadas. Los
contratos de entrada de las herramientas configuradas se pueden consultar
también en el [grafo semántico](../semantic/README.md). Las interfaces del
turno nativo y MCP están documentadas en [Contratos de agentes](agent-contracts.md).

Los **8** errores de análisis quedaron registrados en XML de pruebas o
fixtures de `l10n_in_tally_import`, `l10n_uy_edi` y `test_assetsbundle`.
Se verificó que el catálogo y el índice contienen exactamente los mismos
1.634 nombres. Todas las dependencias de addon declaradas se resolvieron
por nombre y todos los addons instalados tenían instaladas sus dependencias
declaradas. Esta comprobación se limita a dependencias entre addons.

El índice contiene declaraciones del código disponible. Las rutas heredadas,
el orden de extensiones, las vistas combinadas, los permisos efectivos y el
resultado de una llamada dependen de la base. El registro activo aporta
evidencia de extensiones de modelos y rutas ya resueltas en `inv00_lab`.
El registro del navegador se inspeccionó en dos contextos de la base de
referencia. El acceso público tenía **15 categorías, 136 entradas y 36
servicios**. El cliente interno tenía **54 categorías, 1.021 entradas y 97
servicios**, incluidos `aiChatLauncher` y `ai.client_tools`. Esos contextos
representan las aplicaciones cargadas en cada página. Los addons desinstalados
se representan por código y manifiesto. Las salidas de las herramientas sin
esquema formal se clasificaron por su productor y forma de retorno en el código.
El detector de registros y parches de JavaScript reconoce formas literales
comunes. Las declaraciones generadas dinámicamente y las bibliotecas de
terceros en directorios excluidos quedan fuera de ese análisis. Para los
archivos que se pudieron leer se conserva una huella por addon. Los fallos de
lectura o sintaxis se identifican por nombre y archivo.
[Manifiestos de Odoo](https://www.odoo.com/documentation/20.0/developer/reference/backend/module.html),
[API ORM](https://www.odoo.com/documentation/20.0/developer/reference/backend/orm.html)

El índice contiene 82 definiciones fuente cuyo nombre empieza por _ai_tool_
en nueve carpetas, además de dos funciones de entrada de ai_crm. Ese total no
representa herramientas registradas: incluye métodos heredados/helpers y
código de addons desinstalados o no resolubles como addon. Las 41 herramientas
configuradas en inv00_lab se reconciliaron con sus productores. La
[clasificación de efectos](../effects/README.md) separa capacidad configurada
de código disponible.

## Reproducir

Con los contenedores ya activos, ejecutar desde la raíz de Odoograph:

```powershell
$inventoryDir = 'specs/001-mapa-agentes-odoo/inventory'
Get-Content -Raw -Encoding utf8 "$inventoryDir/collect_inventory.py" |
  docker exec -i odoo20_app python3 /opt/odoo/setup/odoo shell -c /etc/odoo/odoo.conf -d inv00_lab --no-http --log-level=error
if ($LASTEXITCODE -ne 0) { throw 'El recolector falló' }
foreach ($file in 'snapshot.json','addons.jsonl','structure.jsonl.gz','registry-contracts.json.gz') {
  docker cp "odoo20_app:/tmp/odoo-inv00-catalog/$file" "$inventoryDir/$file"
  if ($LASTEXITCODE -ne 0) { throw "No se pudo copiar $file" }
}
```

Para consultar un addon concreto, por ejemplo `ai_mcp`:

```powershell
Get-Content "$inventoryDir/addons.jsonl" |
  Select-String '^\{"addon":"ai_mcp",'
python -c 'import gzip, json, sys; f=gzip.open(sys.argv[1], "rt", encoding="utf-8"); print(json.dumps(next(row for row in map(json.loads,f) if row["addon"] == sys.argv[2]), indent=2, ensure_ascii=False))' "$inventoryDir/structure.jsonl.gz" ai_mcp
```

### Registros web y salidas de herramientas

La [captura del navegador](collect_browser_registry.mjs) usa un perfil headless
temporal y un usuario interno temporal. El usuario y el contacto se eliminan al
cerrar la captura. Puede pasarse la ruta de Chrome como primer argumento.

```powershell
node "$inventoryDir/collect_browser_registry.mjs"
$toolOutput = Get-Content -Raw -Encoding utf8 "$inventoryDir/collect_tool_outputs.py" |
  docker exec -i odoo20_app python3 /opt/odoo/setup/odoo shell -c /etc/odoo/odoo.conf -d inv00_lab --no-http --log-level=error
if ($LASTEXITCODE -ne 0) { throw 'Faltan los contratos de herramienta' }
$result = @($toolOutput | Where-Object { $_ -like 'INV00_TOOL_OUTPUTS=*' })
if ($result.Count -ne 1) { throw 'Faltan los contratos de herramienta' }
$result[0].Substring('INV00_TOOL_OUTPUTS='.Length) |
  Set-Content -Encoding utf8 "$inventoryDir/tool-outputs.json"
```
