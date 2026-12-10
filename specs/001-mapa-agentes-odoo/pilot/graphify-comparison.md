# Comparación exploratoria en ERPNext

Se compararon tres recuperadores con el mismo lector sobre
[ERPNext `c40c6db`](https://github.com/frappe/erpnext/tree/c40c6db67087d1766d1e64bf8e650ee941076f9d).
El corpus incluyó 484 archivos Python de `stock`, `buying` y `controllers`.
Se cotejaron los 484 blobs con Git, normalizando los saltos de línea de
Windows. Las seis preguntas examinan contabilización de existencias,
recepción y pedido de compra, persistencia de cantidades, inspección de
calidad y cancelación. Los resultados corresponden a lectura estática.

## Condiciones

- **A · Búsqueda convencional.** Una consulta `ripgrep` con clasificación
  léxica de coincidencias y lectura de fragmentos de código.
- **B · Graphify.** Índice generado con `graphifyy==0.9.129` y
  `extract --code-only`. Consulta oficial `query` con semilla de símbolo,
  profundidad 2 y presupuesto interno de 2.400 tokens. La prueba usa las
  ubicaciones que devuelve la CLI para seleccionar fragmentos.
- **C · Grafo tipado con recuperación selectiva.** Adaptador experimental
  de ERPNext inspirado en las relaciones de Odoograph. Recorre hasta tres
  saltos de llamadas y usa la herencia para resolver métodos cuando
  encuentra una declaración única. Los sitios con despacho sin resolver
  conservan su ubicación sin afirmar un destino. El brazo mide el
  adaptador y su recuperador sobre ERPNext.

Cada brazo recibió la misma pregunta, términos de búsqueda y nombre de
símbolo inicial. Cada consulta generó hasta nueve fragmentos en un máximo
de 4.800 bytes, con el mismo empaquetador y el mismo código disponible.
El modelo `claude-haiku-4-5-20251001` hizo una lectura por ensayo, a
temperatura 0, con hasta 512 tokens de salida y esquema JSON estricto.
El esquema final restringe las citas a los identificadores de los
fragmentos entregados en cada ensayo.
Se usaron los seis órdenes posibles de brazos, uno por tarea, con una
asignación reproducible. El modelo recibió preguntas y fragmentos de
código público. Las respuestas esperadas y sus localizadores se usaron
localmente para evaluar.

El [manifiesto](graphify-tasks.json) contiene tres hechos por tarea.
**Cobertura** exige que todos los localizadores exigidos por un hecho
entren en el contexto. **Exactitud** compara el valor al identificador
o nombre esperado. **Acierto con evidencia** exige exactitud y que las
citas cubran esos localizadores. La rúbrica es conservadora y puede
omitir otras líneas que sustenten una respuesta equivalente. Se cuentan
por separado abstenciones, respuestas incorrectas y errores de ejecución.

## Resultados

| Métrica | A · Búsqueda | B · Graphify | C · Grafo tipado |
|---|---:|---:|---:|
| Hechos con evidencia entre los candidatos, antes de recortar | 18/18 | 7/18 | 10/18 |
| Hechos con evidencia entregada al modelo | 2/18 | 4/18 | 7/18 |
| Respuestas exactas | 7/18 | 10/18 | 9/18 |
| **Respuestas exactas con la evidencia citada** | **2/18** | **4/18** | **6/18** |
| Tareas completas con evidencia | 0/6 | 0/6 | 0/6 |
| Abstenciones | 8 | 6 | 8 |
| Respuestas incorrectas distintas de nulo | 3 | 2 | 1 |
| Tokens de entrada / salida | 14.460 / 378 | 13.882 / 403 | 14.530 / 397 |
| Consultas de recuperación / inferencias | 6 / 6 | 6 / 6 | 6 / 6 |
| Mediana de recuperación y empaquetado | 1,342 s | 2,197 s | 0,011 s |
| Mediana de inferencia | 3,082 s | 3,177 s | 2,668 s |
| Coste estimado de inferencia (USD) | 0,016350 | 0,015897 | 0,016515 |

Las 18 pruebas finales terminaron sin errores de API, de recuperación
ni de formato de cita. Los 18 recuentos preliminares de tokens quedan
fuera de la latencia de inferencia. Las medianas de recuperación de
A y B incluyen el arranque de sus procesos. C consulta un índice ya
cargado en Python. Los tiempos de construcción se registran aparte.

La tanda final costó **0,048762 USD** según los tokens del proveedor y la
tarifa de Haiku 4.5. Las tres tandas sumaron **0,148868 USD**.
En la primera, el orden variable de empates de ripgrep cambió los seis
contextos de A entre la prueba en seco y la ejecución real. En la
segunda, el esquema de texto libre permitió 25 campos de cita con
valores distintos de los identificadores. Se conservaron ambas tandas
como diagnóstico. Tras fijar el orden y restringir las citas, la prueba
en seco y la tanda final coincidieron en los 18 contextos.
[Tarifa oficial de Haiku 4.5](https://platform.claude.com/docs/en/models/haiku-4-5/overview)

## Qué explica las diferencias

- **El recorte domina la búsqueda convencional.** Sus candidatos
  cubrían los 18 hechos. El empaquetado entregó evidencia completa para
  dos. Una segunda lectura guiada por los resultados podría recuperar
  candidatos que el primer recorte dejó fuera.
- **El grafo tipado aportó evidencia útil en un recorrido concreto.**
  En ERP-03 entregó los localizadores exigidos para seguir el registro de
  existencias hasta la actualización del Bin. El lector citó bien los
  dos helpers. Para la escritura identificó `frappe.db.set_value` y citó
  su implementación, pero omitió la cita al sitio de llamada que
  completaba el recorrido.
- **Graphify aportó más evidencia en la cancelación.** En ERP-06
  respaldó dos hechos y el adaptador tipado respaldó uno. En ERP-02 los
  tres recuperadores dejaron incompleta la evidencia de los tres hechos,
  aunque los lectores produjeron varios identificadores correctos.
  La diferencia entre acierto y acierto con evidencia importa al
  documentar un camino de ejecución.

## Alcance de la interpretación

La comparación aísla un paso de recuperación y una inferencia. Las
preguntas se escribieron al revisar el corpus y quedan abiertas para
reproducir el piloto. Las seis preguntas y el único lector limitan la
generalización. Esta prueba aporta evidencia sobre qué recuperó cada
variante con ese presupuesto. La validación confirmatoria requiere tareas
reservadas y múltiples pasos con las mismas facultades de búsqueda y
lectura para todos los brazos.

La decisión es continuar con la validación confirmatoria sobre Odoo.
La hipótesis a comprobar es que las relaciones tipadas mejoran la
selección inicial y que abrir después los localizadores de cada salto
mejora la cobertura con citas. El protocolo debe permitir que las
tres variantes hagan lecturas adicionales con el mismo presupuesto.

Graphify publica un incremento de 70,8 % a 82,0 % de cobertura de hechos
en seis preguntas de ERPNext. Su protocolo da al agente Opus 4.8 hasta
14 turnos, grep/lectura/listado en ambos brazos y una herramienta adicional
en el brazo Graphify. Emplea unos 140.000 tokens por consulta y acepta
crédito parcial. Sus porcentajes describen ese protocolo.
[Metodología y resultados publicados por Graphify](https://github.com/Graphify-Labs/graphify/blob/v8/BENCHMARKS.md#results-code-intelligence)

## Reproducir

1. Obtener la revisión del enlace inicial. Copiar a un directorio de
   trabajo los `.py` rastreados por Git bajo las tres carpetas del corpus,
   conservando las rutas desde la raíz. Excluir segmentos `tests` y
   archivos cuyo nombre empiece por `test_`.
2. Instalar `graphifyy==0.9.129` en un entorno temporal de Python 3.13.
   Desde el corpus, ejecutar `graphify extract . --code-only`. El índice
   de la prueba contenía 6.851 nodos y 16.466 aristas. La extracción
   tardó 58,66 s y el índice tipado, 4,00 s en la primera comprobación.
3. Desde el repositorio de Odoograph, ejecutar
   `python tools/compare_public_graphs.py --corpus <corpus> --graphify <ejecutable> --out <resultado.json>`.
   Esto reproduce la selección sin llamadas de pago. Añadir `--live` y
   suministrar `ANTHROPIC_API_KEY` mediante el mecanismo local de
   credenciales para medir con el proveedor. El ensayo usó Python 3.14.10
   y ripgrep 15.2.0.
4. El [resumen verificable](graphify-comparison-summary.json) conserva
   ubicaciones, métricas y puntuaciones por hecho. Las ubicaciones se
   refieren a la revisión indicada. Las huellas identifican los ficheros
   de la ejecución en Windows.
