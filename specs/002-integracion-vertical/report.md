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
- Captura de negocio: 0 llamadas a proveedor, 1 petición al receptor,
  0 registros de ensayo restantes (verificado de nuevo por SQL al cerrar).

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

## Siguiente paso propuesto

1. Repetir R4 con un brazo base de observaciones crudas, sin estados
   derivados, en varios casos (denegado, parcial, revertido) y con n > 1.
   Requiere aprobar más turnos de IAP.
2. Capturar en vivo al menos una ejecución de cron o automatización y una
   de MCP, para pasar esas familias de «solo histórica» a observada.
