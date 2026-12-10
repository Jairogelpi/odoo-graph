# Resultado del piloto sintético A/B/C

El 10 de diciembre de 2026 se ejecutaron las **18 pruebas previstas** con
`claude-haiku-4-5-20251001`. Se conservaron las seis tareas, el orden
registrado y el oráculo del piloto. Las 18 ejecuciones terminaron con
`end_turn`, sin errores de API o de herramientas registrados.

## Resultados

| Métrica | A · Búsqueda | B · Búsqueda y grafo disponible | C · Búsqueda, grafo y recuperación disponibles |
|---|---:|---:|---:|
| Aciertos según el contrato estricto | 0/6 | 0/6 | 0/6 |
| Aciertos al extraer el bloque JSON, diagnóstico posterior | 3/6 | 3/6 | 3/6 |
| Hechos exactos cubiertos en el diagnóstico | 11/14 | 11/14 | 11/14 |
| Tokens de entrada | 21.510 | 20.367 | 21.344 |
| Tokens de salida | 2.185 | 2.004 | 1.981 |
| Llamadas de inferencia | 20 | 18 | 18 |
| Llamadas a herramientas locales | 29 | 25 | 24 |
| Llamadas al grafo o a recuperación selectiva | 0 | 0 | 0 |
| Bytes devueltos por herramientas | 4.794 | 4.307 | 4.209 |
| Latencia mediana por ejecución | 4,93 s | 4,54 s | 4,48 s |
| Coste estimado de inferencia | 0,032435 USD | 0,030387 USD | 0,031249 USD |

El coste agregado fue **0,094071 USD** según los 63.221 tokens de entrada
y los 6.170 de salida reportados y la tarifa fijada en el manifiesto.
Es una estimación a partir de la telemetría del proveedor, sin contraste
con factura. Hubo además 56 llamadas de recuento previo. La latencia
incluye el recuento, la inferencia y las herramientas. Ninguna ronda
reportó uso de caché.

## Interpretación

1. **El contrato de salida falló en las 18 ejecuciones.** Todas incluyeron
   un bloque JSON envuelto en prosa. La puntuación primaria de 0/18 se
   conserva. Para diagnosticar el contenido se extrajo, después de la
   ejecución, un único bloque JSON por respuesta y se aplicó el mismo
   oráculo exacto.
2. **El oráculo textual distingue paráfrasis equivalentes.** Las nueve
   diferencias diagnósticas corresponden a tres campos repetidos en los
   tres brazos. Las respuestas usaron «message acceptance» frente a
   «acceptance», «discovery of the protocol and rejection without a
   credential» frente a «discovery and rejection without credentials»,
   y «configuration only» frente a «configuration». Se conservan los
   resultados exactos y las diferencias para una futura rúbrica tipada.
3. **La variante prevista de acceso no se ejercitó.** B hizo 16 búsquedas
   y nueve lecturas. C hizo 15 búsquedas y nueve lecturas. Con cero
   consultas al grafo y cero recuperaciones selectivas, las diferencias
   de coste, latencia y llamadas no acreditan una ventaja del grafo.
4. **El piloto es exploratorio y sintético.** La muestra no permite
   estimar ventaja sobre Odoo Enterprise ni dimensionar por sí sola el
   benchmark confirmatorio. Antes de abrir tareas reservadas conviene
   verificar la salida estructurada y plantear una prueba separada de
   adopción guiada del grafo con tareas que requieran relaciones útiles.

## Trazabilidad

El [resultado estructurado](real-run-summary.json) conserva las dos
puntuaciones, los costes, las métricas por brazo, los resultados por
tarea, el manifiesto de ejecución y el hash de las evidencias.
Las respuestas completas y los identificadores de petición permanecen
fuera del repositorio, en el almacén local de evidencias.
