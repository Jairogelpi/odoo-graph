# Informe · INV-00.13 · Integración vertical sobre Odoo 20

**Rama** `codex/002-integracion-vertical` · **Base** `44a6600` ·
**Laboratorio** `inv00_lab`, Odoo `20.0+e-20261202`, Docker local.

## Resultado

El prototipo de solo lectura reconstruye una ejecución de agente con los
diez campos pedidos: agente, solicitante, compañía, configuración,
herramienta, propuesta, autorización efectiva, registro, estado previo y
posterior, persistencia, efecto externo y referencias resolubles. Cada
vista combina relaciones con ID estable, hechos tipados y referencias
con huella SHA-256 sobre su fuente declarada (`validation.json`).

Es una demostración acotada a datos sintéticos: no prueba cobertura
universal ni rendimiento en producción.

## R3 · Validación empresarial

Cinco casos sintéticos en cuatro módulos, cotejados con lecturas SQL
independientes antes y después, y con un receptor HTTP de loopback.

| Caso | Módulo | Resultado observado | Herramienta OK | Persistido | Testigo |
| :--- | :--- | :--- | :---: | :---: | :---: |
| `sales_confirmed` | Ventas | Escritura confirmada, receptor HTTP 202 | true | true | coincide |
| `purchase_denied` | Compras | `AccessError` antes de escribir | false | false | coincide |
| `stock_partial` | Inventario | `ValueError` tras escribir; el valor sobrevive | false | true | coincide |
| `stock_concurrent` | Inventario | Valor cambiado por otro escritor; `no_matching_records` | false | false | coincide |
| `account_rollback` | Contabilidad | Escritura correcta revertida | true | false | coincide |

- 5/5 coincidencias con el oráculo fijado en `run_inv00_vertical.py`.
- El efecto externo de ventas queda `unknown`: el 202 solo acredita
  aceptación, no aplicación.
- `stock_partial` muestra el falso positivo de atribución que se evita:
  la herramienta falla y, aun así, el cambio persiste.
- Captura de negocio: 0 llamadas a proveedor y 1 petición al receptor.
- **Corrección (INV-00.13.1).** El recuento de «0 registros restantes» solo
  incluía los IDs creados explícitamente. Al borrar un usuario, Odoo conserva
  su contacto. Quedaban tres contactos sintéticos `INV13-*`: dos de usuarios
  restringidos y uno de agente del primer intento fallido. Se eliminaron y
  las sondas cuentan ahora también los contactos con el prefijo del ensayo.

## R2 · Cobertura por familia

| Familia | Trazas históricas | Ejecución nueva | Clasificación |
| :--- | :---: | :---: | :--- |
| Chat nativo | 3 | 1 (`sales_confirmed`) | atribución demostrada |
| Acción IA síncrona | 1 | 0 | solo histórica |
| Campo IA | 1 | 0 | solo histórica |
| Automatización | 3 | 0 | solo histórica |
| Cron | 1 | 0 | solo histórica |
| MCP | 1 | 0 | solo histórica |
| Subagentes | 1 | 0 | solo histórica |

Solo el chat nativo tiene una ejecución nueva capturada en esta fase. Las
otras seis familias están enlazadas a evidencias anteriores, pero la
captura viva de `_ai_tool_run` no se ha comprobado en ellas. Fuera de
alcance: ejecuciones no observadas y efectos sin testigo independiente.

## R4 · Integración agéntica

Un agente nativo de Odoo (IAP, `gemini-3.8-flash`, un turno por brazo)
consultó la ejecución `sales_confirmed` mediante una acción de servidor
temporal de solo lectura.

| Brazo | Fuente | Llamadas | Comprobaciones | Contrato | Tiempo |
| :--- | :--- | :---: | :---: | :--- | ---: |
| Base | Observaciones | 1 | 7/7 | JSON con valla | 4135 ms |
| Estructurado | Observaciones + hechos + relaciones | 1 | 7/7 | JSON con valla | 3988 ms |

- Ambos brazos distinguieron persistencia (`true`) de efecto externo
  aplicado (`unknown`) y copiaron el ID de la evidencia.
- La guarda funcionó: un principal ajeno recibió `Execution unavailable`.
  Las ejecuciones usaron al usuario y la compañía esperados.
- No se observó variación de crédito (9.8626 → 9.8626). Lo más probable
  es que el saldo no se refresque dentro de la transacción. No es
  prueba de coste cero.
- Cero sesiones persistentes, acciones o agentes restantes (rollback).

**Limitación principal.** La comparación no discrimina. Las
observaciones del brazo base ya incluían `external.state = "unknown"`,
un hecho derivado, así que el brazo base no carecía de verdad de la
extracción estructurada. Con n = 1 por brazo y la clasificación filtrada,
el empate 7/7 no muestra que los hechos tipados aporten valor ni que no
lo aporten. Se respetó el límite previo de dos turnos.

## Sobrecoste de instrumentación

Seis pares alternos sobre la misma escritura nativa de borrador en ventas,
dentro de una transacción revertida:

- Mediana sin captura: 32.47 ms. Mediana con captura: 28.28 ms.
  Diferencia pareada mediana: −4.40 ms. El primer par de control
  (102.9 ms) es de arranque en frío.
- Coste directo de la consulta testigo: mediana 0.50 ms.
- Consulta de las cinco vistas: 285 ms en total.

Con seis pares, el sobrecoste no se distingue del ruido. Lo único que se
puede afirmar es que no se observó un coste mayor que el ruido de medida.

## Verificación

- `tools/test_inv00_vertical.py`: 5 pruebas, incluido el rechazo de
  referencias alteradas y de IDs desconocidos.
- Las ocho comprobaciones de `.github/workflows/inv00-integrity.yml`
  pasaron en local.
- Las capturas privadas siguen en
  `%LOCALAPPDATA%/Odoograph/evidence/inv00-vertical-44a6600`. El
  repositorio solo contiene la versión saneada (`lab.json`, `validation.json`).

## R5 · Límites mantenidos

Sin cambios en el núcleo de Odoo ni interfaz comercial. Sin datos
empresariales reales. La reserva confirmatoria y los controles de
redistribución siguen cerrados.

## Siguiente paso propuesto (cubierto en INV-00.13.1)

1. Repetir R4 con un brazo base de observaciones crudas, sin estados
   derivados, en varios casos (denegado, parcial, revertido) y con n > 1.
   Requiere aprobar más turnos de IAP.
2. Capturar en vivo al menos una ejecución de cron o automatización y una
   de MCP, para pasar esas familias de «solo histórica» a observada.

---

# INV-00.13.1 · Comparación discriminante y capturas vivas

Base `f97cce0`. Capturas privadas en
`%LOCALAPPDATA%/Odoograph/evidence/inv00-vertical-f97cce0`. Versiones saneadas:
`lab-live.json`, `validation-live.json` y `agent-comparison.json`.

## R6 · Comparación con el agente

Mismo modelo nativo (IAP, `gemini-3.8-flash`). Cinco casos × 3 repeticiones ×
2 brazos = 30 turnos, todos completados. El orden de los brazos se sorteó con
semilla. El brazo base solo recibe observaciones crudas: el error de la
herramienta, los testigos SQL y el estado HTTP del receptor. Gasto observado:
0,0365 créditos (9,8600 → 9,8235).

| Brazo | Campos acertados | Afirmaciones indebidas | Abstenciones correctas | Errores con criterio indulgente |
| :--- | ---: | ---: | ---: | ---: |
| Base | 86/105 | 19 | 8/27 | 3 |
| Estructurado | 105/105 | 0 | 27/27 | 0 |

- En autorización, persistencia, solicitante, compañía y evidencia ambos
  brazos aciertan el 100 % en los 15 turnos. Los hechos tipados no mejoraron
  la lectura del estado empresarial.
- Los 19 errores del brazo base están en `accepted` y `external_applied`, en
  casos sin receptor. En 16 respondió `false`. Eso es defendible si se lee como
  «no hubo envío», así que con el criterio indulgente no cuentan como error.
- Quedan 3 errores reales: el brazo base dijo que el receptor *aceptó*
  (`true`) en `account_rollback` (2) y `stock_partial` (1), sin que existiera
  ningún receptor.
- Conclusión acotada: la extracción estructurada elimina las afirmaciones sobre
  efectos externos no observados. No muestra mejora en los campos de negocio.
  Con n = 3 por celda, un modelo y casos sintéticos, no se puede generalizar.

## R7 · Automatización en vivo

Regla `on_write` sobre un pedido sintético, con agente nativo y respuestas de
modelo controladas (0 llamadas a proveedor). Dos transacciones, como en
producción: el disparo y, después, la respuesta del modelo.

- El gancho vio `ai_tool_load_skills` y `ai_tool_update_records` ejecutadas como
  el solicitante y en su compañía, con `auto_confirm` y confirmación automática.
- SQL confirma el valor nuevo, pero `write_uid = 1` (superusuario), no el
  solicitante. Diagnóstico: el disparo previo del mismo usuario ya había dejado
  `write_uid` con su ID. La escritura de la herramienta no lo marca como
  modificado, así que el vaciado final, hecho desde un entorno de superusuario,
  sella `write_uid = 1`. No se ha comprobado qué entorno hace ese vaciado en el
  callback HTTP real.
- El extractor no afirma: persistencia `unknown` y cobertura
  `partial_attribution`. Para el testigo es un falso negativo conservador.
- Límite del gancho: al crear o modificar una `base.automation`, Odoo
  reconstruye las clases del registro. Un parche sobre
  `registry["ir.actions.server"]` dejó de ver los despachos. Hubo que
  interceptar la clase que define `_ai_tool_run`.

## R8 · MCP en vivo

Llamadas HTTP reales a `/mcp` (`initialize` 200, notificación 202,
`tools/list` 200 con 7 herramientas) con claves de ámbito `mcp` de usuarios
sintéticos.

| Caso | `tools/call` | Fila en SQL | Gancho en proceso | Extractor |
| :--- | :--- | :--- | ---: | :--- |
| `mcp_write` (vendedor) | 200, sin error | cambia, `write_uid` = titular de la clave | 0 | herramienta OK, persistencia `unknown` |
| `mcp_denied` (sin ventas) | 200 con `isError`, `AccessError` de `sale.order` | sin cambio (mismo `xmin`) | 0 | herramienta fallida, persistencia `false` |

- El despachador ejecuta con `sudo()` y confirmación forzada, pero los permisos
  del modelo de negocio siguen aplicándose. Se ha comprobado con un usuario y
  un modelo.
- El gancho dentro del proceso no ve MCP: la petición la sirve otro worker.
  Sin la transacción del escritor, la atribución queda parcial aunque SQL y la
  respuesta HTTP coincidan.
- La herramienta de escritura aparece en `tools/list` también para el usuario
  sin permiso. El rechazo llega al ejecutar.

## Validación de la captura viva

3 casos: 1 coincidencia exacta, 2 abstenciones conservadoras y 0 afirmaciones
indebidas. Restos: 0 (pedidos, contactos, usuarios, claves, reglas, agentes y
canales comprobados por SQL). Las ocho comprobaciones del flujo de integridad
pasan en local, con 6 pruebas en `test_inv00_vertical.py`.

## Siguiente paso propuesto

1. Capturar `write_uid` en un callback HTTP real de IAP, para saber si el sello
   del superusuario ocurre también fuera de la sonda.
2. Para MCP, vincular la transacción del worker (por ejemplo, con un registro
   de servidor del lado de Odoo, sin tocar el núcleo) y pasar de atribución
   parcial a demostrada.
3. Repetir R6 con otro modelo nativo y fijar antes una regla de puntuación para
   «sin envío».
