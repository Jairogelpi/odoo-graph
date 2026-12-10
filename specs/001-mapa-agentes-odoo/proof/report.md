# INV-00.11.04 · Cadenas de evidencia

Se verificó `0cc3b4414f404a55e0bd56df3b6fc391da6d8328`. Sus resultados,
casos negativos y evaluaciones se mantienen intactos. Se ejecutaron
los cinco experimentos del [protocolo](protocol.md) sobre datos de
desarrollo. La [revisión de antecedentes](related-work.md) sitúa la
representación en la literatura de procedencia, citación, evidencia
de varios pasos, argumentación y verificación de afirmaciones.

## 1. Diagnóstico de los 112 hechos

Coincidieron los hashes de las 28 ejecuciones y del contexto de
INV-00.11.03. La auditoría reprodujo los **108 valores correctos** y
los **31 hechos con respaldo completo** según la rúbrica original.

| Observación principal | Hechos |
|---|---:|
| Evidencia citada completa según la rúbrica original | 31 |
| Cita incompleta con el conjunto exigido disponible | 45 |
| Alternativa plausible para una cita rechazada por la rúbrica | 28 |
| Conjunto exigido ausente entre candidatos | 2 |
| Conjunto exigido perdido al empaquetar | 2 |
| Valor incorrecto con evidencia completa disponible y causa desconocida | 4 |

Hubo evidencia estricta entre candidatos para 110 hechos y en el
contexto para 108. Todos los hechos tuvieron al menos una cita válida
en sentido referencial. Diez citaron algún pasaje con un localizador
de evidencia competidora. Que una cita identifique un pasaje permite
comprobar referencias y cobertura. La influencia de cada pasaje en
la decisión interna del lector sigue siendo desconocida.

La [auditoría de alternativas](historical-alternatives.json) revisó
cinco campos. Por ejemplo, la línea del registro que declara activo el
método en North v2 ya identifica el método y el alcance. La rúbrica
también pedía la línea de declaración del método. En una lectura
retrospectiva, las alternativas podrían sumar 28 hechos a los 31
estrictos. No hubo adjudicación independiente de esas alternativas.
El registro original conserva la puntuación y cada [clasificación por
hecho](historical.json) conserva las anclas que faltaban.

## 2 y 3. Suficiencia y representación

Seis casos ficticios, dos afirmaciones por caso y 36 respuestas
terminaron con el contrato JSON válido. A–E recibieron los mismos
registros por tarea. S fue el control separado con selección por
oráculo y formato A. La representación se construyó localmente.
La rama E recibió vacíos, roles cubiertos y conflictos de alcance
inferidos solo de sus registros.

| Variante | Valores exactos / 12 | Afirmaciones con respaldo / 12 | Tareas completas / 6 | Afirmaciones sin respaldo | Tokens reales entrada / salida |
|---|---:|---:|---:|---:|---:|
| A · Fragmentos independientes | 12 | 8 | 2 | 3 | 6.891 / 304 |
| B · Agrupación por entidad | 12 | 8 | 2 | 3 | 6.993 / 301 |
| C · Relaciones explícitas | 11 | 10 | 4 | 0 | 7.103 / 306 |
| D · Premisas con referencias | 11 | 10 | 4 | 2 | 7.399 / 311 |
| E · Premisas y suficiencia | 11 | 10 | 4 | 2 | 7.985 / 311 |
| S · Control con evidencia suficiente | 11 | 10 | 4 | 2 | 6.692 / 302 |

C aportó dos afirmaciones respaldadas adicionales y eliminó las tres
afirmaciones sin respaldo de A. Su entrada costó un 3,1 % más en
tokens. C coincidió con el estado derivado de las fuentes visibles en
12 de 12 afirmaciones. Su único valor diferente del oráculo global
fue una abstención en Q05. A acertó por inferencia el valor falso de
Q05 sin recibir el comprobante que establecía ese resultado. S recibió
el comprobante y pudo refutar la entrega. La diferencia identifica una
penalización de la abstención contextual en la guarda de exactitud
global. La guarda predefinida se aplicó sin modificación.

S omitió una premisa en Q03 y confundió información insuficiente
con refutación en Q04, aun con las fuentes diagnósticas disponibles.
En Q04, C emitió el estado correcto y omitió la referencia de la
aceptación técnica, exigida para documentar qué quedó probado.
D y E también confundieron la ausencia de comprobante con refutación
en ese caso. E añadió información de alcance, con el mismo resultado
observado que D. El control de suficiencia es una medición diagnóstica,
sujeta al contrato, al modelo y a la rúbrica del ensayo.

La mediana de representación fue de 0,051 a 0,087 ms y la de
inferencia de 1,518 a 1,844 s según el brazo. El coste estimado,
calculado a partir del uso devuelto por la API, fue **0,052238 USD**.
El [resumen](summary.json) registra precisión de citas según anclas,
roles cubiertos, latencia, coste, respuestas y verificaciones
por afirmación.

## 4 y 5. Alternativas, contradicciones y verificación

El verificador determinista reprodujo los 12 estados del fixture
completo. Las pruebas ejercitaron fuentes alternativas, falta de un
comprobante, conflicto vigente, registro obsoleto, versión distinta,
compañía y actor distintos, éxito técnico, ejecución parcial y
evidencia condicional. También rechazaron referencias desconocidas,
cambios de contenido y conclusiones respaldadas por una sola réplica
cuando el conjunto visible contenía una réplica vigente opuesta.

La comprobación detectó una contradicción en el caso Q03 y mantuvo
el estado insuficiente de la entrega de Q04. Al aplicar la guarda
de conflicto sobre todas las fuentes visibles, hubo 44 verificaciones
estructurales de conclusiones decidibles y cero verificaciones que
discrepasen de la rúbrica estricta en esta muestra. El cálculo depende
del catálogo tipado de origen, los roles declarados y el alcance.
Una prueba estructural correcta sigue requiriendo que los registros
fuente sean fieles al acontecimiento empresarial.

## Decisión

Ninguna variante superó todas las guardas prerregistradas. C es el
contraste de presentación más prometedor de esta muestra. Cumple
fundamentación, afirmaciones materiales y coste en tokens, y falla
la exactitud global por la abstención de Q05. Antes de decidir
adopción, conviene revisar esa diferencia con un criterio explícito
entre verdad global y estado demostrable con el contexto entregado,
y con anotación independiente de conjuntos alternativos.

El grafo fijo mantiene su función de referencia. El estudio de
descubrimiento y observabilidad de Odoo puede evaluarse por separado
de la mejora de resolución con cadenas. Estas mediciones no abren
la reserva confirmatoria ni fijan la arquitectura del producto.

## Reproducir

- `python tools/test_inv00_proof.py` verifica el contrato, las
  intervenciones y las guardas deterministas.
- `python tools/audit_inv00_proof_history.py --evidence-dir <registros de INV-00.11.03> --output <histórico.json>`
  coteja las huellas y clasifica los 112 hechos sin enviar datos.
- Con `tiktoken==0.12.0` en un entorno de laboratorio,
  `python tools/run_inv00_proof.py` calcula los tokens y huellas.
  `--output <ruta privada nueva>` usa el lector con
  `ANTHROPIC_API_KEY` mediante el mecanismo local de credenciales.
- `tools/summarize_inv00_proof.py` regenera métricas y guardas
  desde las respuestas privadas y el histórico. El resumen público
  conserva las huellas y los datos de las fuentes ficticias.
