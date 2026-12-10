# INV-00.13 · Consulta de ejecuciones de agentes

**Rama** `codex/002-integracion-vertical`  
**Referencia** `44a6600`, constitución 1.0.0.

## Usuario y resultado

Una persona que opera o audita Odoo 20 puede consultar una ejecución
y ver qué agente o principal intervino, la compañía, la configuración,
la herramienta, la operación, la autorización observada, el registro,
los estados previo y posterior, la persistencia, los efectos externos
y la procedencia. El resultado diferencia lo demostrado, lo parcial,
lo desconocido y lo que queda fuera de una captura.

## Requisitos

- **R1. Consulta verificable.** Una entrada de solo lectura por ID
  devuelve relaciones explícitas, hechos tipados y referencias originales.
  Los campos ausentes permanecen desconocidos. Un enlace conceptual
  no se convierte en una ejecución observada.
- **R2. Cobertura por familia.** Registrar chat, acción síncrona, campo IA,
  automatización, cron, MCP y subagentes con sus puntos de observación y
  límites. Distinguir cobertura de herramienta y cobertura de efecto.
- **R3. Validación en laboratorio.** Ejercitar ventas, compras, inventario
  y contabilidad con fixtures sintéticos en Odoo real. Contrastar éxito,
  denegación, parcialidad, rollback, concurrencia y efecto externo
  pendiente con consultas independientes y el receptor local cuando aplique.
- **R4. Comparación agéntica.** En el mismo modelo nativo, comparar
  acceso mediante una herramienta de consulta estructurada y una
  herramienta de lectura de las mismas observaciones fuente. Puntuar
  hechos sustentados, atribuciones indebidas y abstenciones correctas.
- **R5. Límites.** El prototipo no altera el núcleo, no requiere interfaz
  comercial y consulta solo material de investigación autorizado. La
  reserva confirmatoria y las revisiones de redistribución siguen cerradas.

## Aceptación

El informe reconstruye los campos de R1 y resuelve las referencias
dentro de su fuente declarada. Las pruebas incluyen rechazo de una
consulta por un principal ajeno y rechazo de referencias alteradas.
Los testigos independientes acuerdan con los estados decidibles.
Se registran fallos, desconocidos, latencia y coste del ensayo.
Un resultado no observado queda explícito aun cuando haya antecedentes.

## Ampliación INV-00.13.1

Motivo: el informe de INV-00.13 mostró que la comparación agéntica no
discriminaba y que seis familias solo tenían evidencia histórica.

- **R6. Comparación discriminante.** El brazo base recibe solo
  observaciones crudas: el error de la herramienta, las lecturas SQL y el
  estado HTTP del receptor, sin estados derivados ni texto de alcance. El
  brazo estructurado añade hechos tipados y relaciones. Cinco casos,
  tres repeticiones por brazo y orden de brazos aleatorio con semilla.
  Se puntúan aciertos, afirmaciones indebidas y abstenciones correctas.
- **R7. Captura viva de automatización.** Una regla `on_write` con agente
  nativo y respuestas de modelo controladas escribe en un pedido sintético.
  Se registran el despacho de la herramienta, la transacción, el commit y
  los testigos SQL.
- **R8. Captura viva de MCP.** Dos llamadas HTTP reales a `/mcp` con una
  clave de ámbito `mcp`: una escritura permitida y una denegada para un
  usuario sin permiso. Se comprueba si un gancho dentro del proceso
  observa la llamada servida por otro worker. Sin transacción observada,
  la atribución queda parcial aunque SQL muestre el cambio.

Aceptación: el informe separa lo que dice el testigo de lo que concluye
el extractor y registra los falsos negativos conservadores. Cero registros
de ensayo restantes. Turnos IAP ≤ 30, con parada si el saldo baja de 8
créditos. Sin compra de créditos.