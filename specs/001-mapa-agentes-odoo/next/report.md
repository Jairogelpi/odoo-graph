# Resultado de desarrollo · Recuperación activa

Se conserva `c1504d1` como referencia experimental. Las métricas nuevas
describen el desarrollo sintético y la lectura de ERPNext. La decisión
sobre superioridad requiere el ensayo confirmatorio sobre Odoo.

## Activación del grafo y contrato de salida

Se cotejó la huella de las 18 ejecuciones históricas. Las 12 con grafo
disponible usaron búsqueda y lectura. Ninguna llamó al grafo. Cada una
de las seis tareas podía obtener todas sus evidencias obligatorias de
un solo documento. Las trazas confirman esas decisiones observables.
El registro histórico no contiene razonamientos ni argumentos de
herramientas con los que identificar una causa interna.

El nuevo contraste usó Claude Haiku 4.5 con las seis tareas anteriores
y cuatro casos sintéticos con evidencias repartidas. Los tres modos
tuvieron el mismo catálogo con grafo, el mismo orden de campos y los
mismos límites. El JSON restringió los tipos de respuesta y los IDs de
cita. El evaluador local exigió que la cita se hubiese presentado al
modelo como texto y que cubriera la combinación de fuentes de la
rúbrica. Equivalencias como `message acceptance` para `acceptance`
se fijaron antes de ejecutar. Una entrega confirmada sigue siendo un
estado diferente de una aceptación.
[Contrato JSON del proveedor](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)

| Métrica | Voluntaria | Guiada | Automática |
|---|---:|---:|---:|
| Pruebas que seleccionaron grafo desde el modelo | 0/10 | 6/10 | 2/10 |
| Consultas a grafo y evidencias del ejecutor | 0 | 0 | 20 |
| Hechos con evidencia recibida | 22/30 | 18/30 | 24/30 |
| Hechos correctos y citados | 17/30 | 13/30 | 16/30 |
| Tareas completas | 5/10 | 3/10 | 6/10 |
| Tareas complejas completas | 0/4 | 0/4 | 1/4 |
| Afirmaciones sin respaldo suficiente | 7 | 6 | 12 |
| Consultas a herramientas / inferencias | 31 / 41 | 33 / 43 | 41 / 31 |
| Tokens de entrada / salida | 70.138 / 2.128 | 74.801 / 2.168 | 59.083 / 1.680 |
| Mediana de tiempo total | 9,898 s | 9,513 s | 7,198 s |
| Coste estimado de inferencia (USD) | 0,080778 | 0,085641 | 0,067483 |

Las 30 respuestas finales cumplieron el contrato JSON. La guía aumentó
la elección observada. En tres casos complejos, después de consultar
el grafo, el lector intentó abrir una ruta inexistente. La respuesta
de vecindad ofrece IDs de evidencia y relaciones. Una transición
directa a rutas resolubles es una hipótesis concreta para la siguiente
ablación. Las trazas no conservan el argumento de la lectura fallida.
El automatismo recuperó pasajes de un solo nodo inicial. Ese alcance
no cubrió todas las pruebas de ninguna de las cuatro tareas repartidas.
Entregó evidencia para más hechos y produjo más afirmaciones sin
respaldo suficiente que la política voluntaria en esta muestra.

Se conservan los intentos técnicos. El primero fue interrumpido por el
transporte antes de registrar un ensayo completo. El segundo registró
cuatro ensayos que agotaron el cupo de herramientas. Se interrumpió al
identificar el problema del turno final. La tanda completa reservó la
última respuesta para emitir el JSON y utilizó una llamada de
herramienta por turno de decisión. El coste observado de la tanda
completa fue **0,233902 USD**. Incluyendo las cuatro filas diagnósticas
con telemetría fue **0,271125 USD**. El consumo de las solicitudes
interrumpidas queda indeterminado.

## Recuperación en ERPNext

Se reutilizaron los 484 archivos públicos y las seis preguntas de
desarrollo fijados en la referencia. Los cuatro recuperadores vieron
las mismas preguntas y semillas. Se usaron hasta tres consultas, 120
localizadores antes de recortar por pregunta y 4.800 bytes o nueve
pasajes después de recortar. Se repitió tres veces con orden
determinista aleatorizado. Las repeticiones de contexto se verifican
por tarea. La prueba midió recuperación local.

Cada hecho puede requerir múltiples anclas, como la declaración de
un método y su sitio de llamada. Un pasaje cuenta como relevante si
cubre al menos un ancla anotada. Esta precisión operativa depende de
la exhaustividad de la anotación. Pasajes sin anclas pueden aportar
contexto válido. Las 23 anclas suman los localizadores distintos de
cada tarea. Los hechos completos requieren todas sus anclas.

| Recuperador | Anclas antes → después | Hechos completos antes → después | Pasajes relevantes antes → después |
|---|---:|---:|---:|
| BM25 con lecturas iterativas | 15/23 → 6/23 | 10/18 → 5/18 | 21/720 → 5/47 |
| Graphify | 17/23 → 4/23 | 12/18 → 3/18 | 58/574 → 3/45 |
| Grafo tipado fijo | 13/23 → 8/23 | 10/18 → 7/18 | 82/636 → 9/43 |
| Grafo tipado adaptativo | 13/23 → 8/23 | 10/18 → 6/18 | 84/720 → 9/44 |

Graphify recuperó más hechos completos en los candidatos y perdió
nueve al seleccionar el contexto. Este resultado corresponde al
empaquetador y la clasificación que lo alimenta. El grafo tipado fijo
entregó más hechos completos en el contexto final. El adaptativo
alcanzó hasta 14 saltos y agotó el límite de trabajo en tres tareas.
Encontró los tres hechos de ERP-03 antes de recortar y entregó dos.
El fijo conservó los tres. Aumentar el alcance de recorrido fue
insuficiente para mejorar la selección final en este conjunto.

| Recuperador | Mediana residente de recuperación y recorte | Inicialización observada | Primera consulta desde corpus, estimación |
|---|---:|---:|---:|
| BM25 con lecturas iterativas | 62,434 ms | 1,109 s | 1,171 s |
| Graphify | 24,032 ms | 38,807 s de extracción y 1,714 s de importación y carga | 40,545 s |
| Grafo tipado fijo | 4,270 ms | 3,458 s | 3,462 s |
| Grafo tipado adaptativo | 11,658 ms | 3,458 s | 3,469 s |

El escenario de arranque suma una construcción observada y la
mediana residente. La lectura del corpus y el inicio de Python son
comunes y se excluyen. La carga de Graphify usa la API interna de
`graphifyy==0.9.129`. La extracción se ejecutó por separado en una
copia sin índice. Los grafos construidos tienen distinto alcance
semántico y representación. La igualdad corresponde a los límites
externos de consulta y contexto, con trabajo interno medido por brazo.
El ensayo no midió costes de mantenimiento ni migraciones reales.

## Identidad de relaciones

Se reconstruyó un grafo de Python con un método que invoca una acción
en otro módulo. El ID propuesto incluye espacio de nombres, origen,
tipo y destino. Cada evidencia añade revisión, ubicación, ordinal y
huella del fragmento. Se comparó con la fórmula de `c1504d1`.

| Cambio | Relaciones retenidas / añadidas / retiradas | Evidencias nuevas |
|---|---:|---:|
| Desplazar la llamada dos líneas | 1 / 0 / 0 | 1 |
| Cambiar el destino | 0 / 1 / 1 | 1 |
| Duplicar en dos líneas | 1 / 0 / 0 | 2 |
| Duplicar en la misma línea | 1 / 0 / 0 | 2 |
| Añadir otro destino en la misma línea | 1 / 1 / 0 | 2 |
| Eliminar la llamada | 0 / 0 / 1 | 0 |
| Renombrar el método de origen | 0 / 1 / 1 | 1 |

La fórmula de referencia perdió la identidad al mover las líneas.
La identidad candidata la conservó y renovó la evidencia. La
prueba cubre vínculos estáticos de llamada con extremos resolubles.
La semántica de condiciones, sobrecargas, alias de renombrado y
versiones reales de addons sigue pendiente. Los IDs históricos se
mantienen disponibles.

## Decisión

La comparación exploratoria separó la selección de herramientas, la
recuperación y la capacidad de citar. Mejorar una etapa no garantizó
mejoras en las demás. El contraste confirmó que la guía puede activar
una herramienta que el modelo omite voluntariamente. El empaquetado y
la transición desde relaciones hacia las fuentes quedaron como factores
por aislar. La comparación de recuperación y de identidad aporta
resultados de desarrollo para fijar las variantes del ensayo.

Continuar la investigación con el [protocolo sobre Odoo](confirmatory.md).
La apertura requiere un corpus autorizado, un custodio de tareas
reservadas y el tamaño fijado tras calibración independiente. La
construcción del producto definitivo queda fuera de esta fase.

## Reproducir

- Ejecutar `python tools/test_inv00_next.py` para verificar el contrato,
  equivalencias, pruebas conjuntas, uso del turno final, recuperación
  adaptativa, ranking reproducible e identidad.
- Preparar el [corpus ERPNext](../pilot/graphify-comparison.md#reproducir)
  con el mismo conjunto de archivos y saltos de línea de la referencia.
  Medir `graphify extract . --code-only` con el índice ausente y guardar
  su duración en `graphify-cold-seconds.txt` dentro del corpus. Ejecutar
  con el Python del entorno Graphify
  `tools/inv00_retrieval.py --corpus <corpus> --output <resultado.json>`.
- Ejecutar `python tools/inv00_adoption.py --historical <traza-original>`
  para cotejar el piloto sin llamadas remotas. La prueba con proveedor
  añade `--budget <límite USD> --output <ruta privada nueva>` y usa
  `ANTHROPIC_API_KEY` mediante el mecanismo local de credenciales.
- `python tools/summarize_inv00_next.py` exporta los recuentos,
  hashes y localizadores de recuperación y los veredictos de adopción.
  Los contadores y veredictos están en el [resumen](summary.json).
  Los registros brutos se conservan en el almacén local de evidencias.
