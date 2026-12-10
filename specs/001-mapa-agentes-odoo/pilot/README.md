# Piloto A/B/C de agentes · preparación local

Referencia de investigación `9e280647bc08bed93b84da99e8891261ef406e0d`.
El [protocolo confirmatorio](../audit/benchmark.md) se conserva. Este piloto
evalúa la capacidad de consultar una estructura que representa un ERP
ficticio y de seleccionar la evidencia adecuada. Los resultados del
piloto no se usarán para estimar la ventaja sobre un corpus real de Odoo
Enterprise ni sustituirán una reserva confirmatoria independiente.

## Condiciones fijadas

- **Corpus del piloto.** Seis documentos sintéticos de autoría propia y
  doce pasajes. Los tres brazos pueden acceder a los mismos documentos.
  B añade consultas de vecindad y C añade pasajes selectivos enlazados a
  un nodo. No se envían capturas, código de Odoo, datos privados ni el
  oráculo. Las dos entradas que consume el runner se comprueban por
  SHA-256 canónico.
- **Tareas.** Seis preguntas, tres brazos por pregunta y un orden
  distinto de los seis posibles para cada una, asignado con semilla fija
  `184303`. Se cubren ejecución,
  permisos, cambio intermedio, efecto externo, evidencia insuficiente y
  versionado. Los fixtures del [preflight anterior](../closure/benchmark-preflight.json)
  se usan para desarrollo. El oráculo del piloto se ejecuta por separado.
  El conjunto confirmatorio sigue sin abrirse y se custodia aparte cuando
  se constituya.
- **Modelo propuesto y fijado en el runner.** `claude-haiku-4-5-20251001`,
  temperatura 0, máximo de cinco rondas, ocho herramientas y 384 tokens
  de salida por llamada. Se usa una versión fechada con tarifa de
  referencia de 1 USD por millón de tokens de entrada y 5 USD por millón
  de salida, según su [ficha oficial](https://platform.claude.com/docs/en/models/haiku-4-5/overview).
  Ninguna ejecución con credenciales, precio, modelo alternativo o
  presupuesto diferente se mezclará con la muestra.
- **Admisión presupuestaria.** Se requiere un límite autorizado y una clave
  vigente en el entorno. Antes de inferir se estima la entrada con el
  proveedor, se añade un margen y se reserva la salida máxima. Este
  cálculo es estimado, no es un tope de facturación del proveedor. El
  runner registra cargo con el uso devuelto y detiene la serie ante un
  error de transporte o una estimación superior al saldo presupuestario.
- **Mediciones.** Uso por ronda, llamadas, errores, latencia, cobertura,
  corrección, coste estimado según la tarifa y bytes de contexto devueltos.
  El tiempo local de carga del grafo sintético se registra por separado.
  El esfuerzo de autoría y el coste de mantenimiento se dejan sin valor
  hasta medirlos. Este fixture no mide coste de construcción del grafo
  real ni conveniencia de amortización.

## Reproducir

```text
python tools/run_inv00_pilot.py --dry-run
python tools/test_inv00_pilot.py
```

La ejecución real usa `python tools/run_inv00_pilot.py --budget-usd <límite autorizado>
--output <archivo nuevo fuera del repositorio>`. Configurar la clave en
`ANTHROPIC_API_KEY` mediante el mecanismo local de credenciales. El comando
`python tools/score_inv00_pilot.py <archivo de resultados>` evalúa las
respuestas sin tener en cuenta el brazo y luego agrega por A, B y C. Un
presupuesto agotado, error de proveedor o ensayo incompleto queda en el
registro. La evaluación piloto es exploratoria.

**Estado.** Las 18 ejecuciones con Anthropic se completaron. El
[informe del piloto](real-run-report.md) conserva la puntuación estricta,
el diagnóstico de formato y las métricas de los tres brazos. El ensayo
confirmatorio sigue pendiente.

La [comparación de recuperadores sobre ERPNext](graphify-comparison.md)
ejercita Graphify y un adaptador tipado con código público real. Usa el
mismo lector en los tres brazos y conserva la selección de evidencia
por pregunta.

## Consolidación técnica a la que se apoya el piloto

`python tools/migrate_inv00.py` asigna IDs deterministas a 5.717 relaciones
semánticas y 79 dinámicas. Identidad, tipo, extremos y procedencia
distinguen relaciones con la misma terna. Mantiene los grafos históricos
en su formato original y proyecta las 12 ejecuciones. Tres ya tenían
nodo semántico y nueve quedan enlazadas desde su traza dinámica. Los
ocho enlaces adicionales son referencias conceptuales. La proyección
no inventa pruebas ni migra silenciosamente el esquema.

El workflow ejecuta controles que rechazan relaciones con extremos
ausentes, evidencia inexistente, selectores inválidos y versiones de
esquema desconocidas. La proyección completa puede escribirse **fuera
del repositorio**, en una ruta nueva, y se clasifica como derivada de su
fuente. El piloto de Anthropic usa un corpus sintético distinto.

## Publicación y contención

El 10 de diciembre de 2026 la API de GitHub indicó que el repositorio de
referencia era público y que tenía cero forks visibles. No había
releases en el listado consultado. Esos datos no informan sobre clones
ni copias externas. La puerta de autorización sigue rechazando los
grupos pendientes en el [registro de publicación](../closure/publication-review.json).
Se separaron el workflow de integridad y el de autorización de
redistribución. El segundo se ejecuta manualmente en un entorno autorizado,
o de forma local con `python tools/verify_inv00.py --publication`, antes de
un push que afecte al material revisado. Un workflow que se ejecuta después
del push no puede contener material que ya llegó a un repositorio público.

La publicación de los pilotos abarca los datos sintéticos, los resultados
agregados, los localizadores del corpus público de ERPNext y los scripts
para reproducir las comprobaciones. Los registros de ejecución y las
proyecciones de los grafos se guardan fuera del repositorio. El registro
de publicación de los artefactos previos conserva el estado de cada grupo.
