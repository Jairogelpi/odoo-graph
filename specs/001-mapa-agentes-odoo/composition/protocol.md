# INV-00.11.03 · Recuperación composicional de evidencias

## Especificación

La referencia de desarrollo es `95b238c`. Se conservan sus resultados,
trazas y controles. La pregunta es cuánto cambia la evidencia que llega
al lector al combinar candidatos, conservar fuentes relacionadas y
consultar lagunas observables. Esta fase utiliza ERPNext público y
fixtures ficticios de autoría propia. La reserva confirmatoria de Odoo
permanece cerrada.

| Hipótesis | Comparación predefinida |
|---|---|
| H1 · Híbrida | Fusión de BM25 con relaciones tipadas frente a las fuentes por separado |
| H2 · Composicional | Empaquetar conjuntos relacionados frente a fragmentos individuales sobre la misma lista de candidatos |
| H3 · Suficiencia | Expandir únicamente una laguna detectada por facetas de la pregunta frente al recorrido composicional sin esa comprobación |
| H4 · Navegación verificable | Resolver IDs de evidencia versionados a los intervalos exactos de la fuente y registrar argumentos de herramientas en los experimentos ficticios |

La unidad confirmatoria sigue siendo la tarea. Los hechos, anclas,
llamadas y costes de esta fase son medidas descriptivas. Las hipótesis
se mantienen abiertas ante mejoras de cobertura con degradación de
fundamentación, permisos, resolución de contradicciones o eficiencia.

## Plan

| Brazo | Recuperación | Empaquetado integrado |
|---|---|---|
| A | BM25 iterativo | Individual |
| B | Graphify 0.9.129 | Individual |
| C | Grafo tipado fijo | Individual |
| D | Grafo tipado adaptativo | Individual |
| E | Fusión recíproca BM25 y grafo fijo | Individual |
| F | Fusión y expansión por llamadas resueltas | Conjuntos relacionados |
| G | F y consulta de facetas ausentes | Conjuntos relacionados |

1. **Empaquetado.** Congelar los candidatos de E por tarea y ejecutar
   selección individual y conjunta. Comparar anclas antes y después,
   hechos completos y redundancia. Es una comparación pareada del
   empaquetador.
2. **Recuperación.** Ejecutar A a G con el empaquetador individual.
   Aplicar el mismo límite de 96 candidatos admitidos y dos presupuestos
   de contexto, 360 y 720 tokens de `o200k_base`, además de 4.800 bytes
   como límite exterior. Registrar trabajo interno distinto por método.
   El tokenizador fija el coste de contexto comparable. Los tokens de
   Anthropic se registran aparte del tokenizador local.
3. **Sistema integrado.** Usar el empaquetador declarado de cada brazo
   y un lector estructurado común en las tareas ficticias nuevas a
   720 tokens. Evaluar las respuestas con evidencia suficiente, los
   errores y el gasto observado. El lector puede resolver un ID de
   evidencia del contexto mediante una herramienta de solo lectura.
   Registrar argumentos, IDs rechazados y resultados de su resolución.
4. **Identidad.** Comparar llamadas estáticas de archivos con cambios
   reales entre revisiones de ERPNext. La afirmación semántica y las
   ocurrencias de evidencia tienen IDs separados. Clasificar retenidas,
   nuevas y retiradas. Revisar casos de identidad conservada con
   localización desplazada. Mantener el esquema histórico.

Los recuperadores reciben la pregunta, semillas explícitas compartidas
y las fuentes. Los tipos de enlace se obtienen del código. La
suficiencia se estima por facetas como versión, autorización, método y
efecto, extraídas de la pregunta y las fuentes. Una faceta presente
es una señal para terminar la búsqueda, cuya precisión se evalúa
después. Las uniones de pasajes premian cobertura complementaria,
enlaces, diversidad de fuentes y bajo solapamiento. Revisiones y
procedencia viajan con el localizador. Los extremos del grafo y los
pasajes se resuelven por identidad de fuente antes de exponerse.

La evaluación recibe por separado los anclajes esperados y sus
conjunciones. El sistema de recuperación y sus parámetros carecen de
acceso a ese archivo durante la selección. Los textos de los fixtures
contienen el conocimiento investigable y las contradicciones. El
oráculo de su puntuación vive en otro manifiesto.

## Tareas y decisión

| Tarea | Evidencia y decisión |
|---|---|
| P01 | Averiguar método, política revista al confirmar y efecto de revocar un permiso |
| P02 | Resolver declaraciones incompatibles de dos revisiones de un servicio |
| P03 | Rastrear persistencia local, aceptación externa y comprobante de entrega |
| P04 | Distinguir comprobante de otra compañía y abstenerse sobre el efecto objetivo |

Por cada brazo y presupuesto se registran cobertura de anclas y hechos,
precisión de pasajes sobre anclas anotadas, retención, redundancia,
presencia de fuentes contradictorias etiquetadas, rutas inválidas,
respuestas completas, afirmaciones sin respaldo, tokens, latencia,
coste observado, construcción y actualización de índices. Las
soluciones dominadas en cobertura, tiempo y tamaño de contexto se
marcan por separado. El mantenimiento de un producto instalado y el
coste de validación humana requieren mediciones adicionales.

La constitución 1.0.0 rige el experimento. I–V y XII exigen contraste
reproducible, evidencia versionada y coste medido. VI–IX y XI se
comprueban con evidencia de solo lectura, alcance, trazabilidad,
identidad y referencias resolubles. X pertenece al estudio visual.
XIII se resolverá con tareas reservadas. XIV conserva trazabilidad
entre hipótesis, tareas, resultados y pruebas en esta extensión. El
[protocolo confirmatorio](../next/confirmatory.md) conserva separadas
las autorizaciones de uso, procesamiento remoto y redistribución.
