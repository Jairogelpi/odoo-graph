# INV-00.11.03 · Resultados exploratorios

Se conserva `95b238c` como referencia. Las comparaciones separan
candidatos, empaquetado y respuesta final. La inferencia se ejecutó
sobre las cuatro preguntas ficticias nuevas. El corpus público de
ERPNext se usó para medir recuperación y estabilidad de identidades.
El diseño y sus límites están en el [protocolo](protocol.md).

## 1. Empaquetado con candidatos fijos

Se verificó la misma huella de candidatos de E por tarea y presupuesto.
Los tokens de contexto son recuentos exactos de `o200k_base`.
La redundancia cuenta líneas repetidas entre pasajes de un mismo archivo.

| Corpus | Presupuesto | Hechos conjuntos conservados, individual / conjunto | Líneas repetidas, individual / conjunto | Tokens totales, individual / conjunto |
|---|---:|---:|---:|---:|
| ERPNext | 360 | 4 / 3 de 18 | 32 / 0 | 1.999 / 1.860 |
| ERPNext | 720 | 5 / 3 de 18 | 36 / 1 | 4.199 / 4.054 |
| Ficticio | 360 | 16 / 16 de 16 | 24 / 0 | 1.343 / 1.321 |
| Ficticio | 720 | 16 / 16 de 16 | 43 / 6 | 2.430 / 2.440 |

El empaquetado conjunto redujo la repetición en los dos corpus. En
ERPNext perdió hechos completos en ambos presupuestos. En el fixture
conservó todos los hechos y redujo de cuatro a dos las anclas de
evidencias rivales presentadas al modelo. Ese recuento incluye
documentación obsoleta y comprobantes fuera de alcance. Conservar
una referencia rival puede ser pertinente si se pide explicarla.

## 2. Recuperación con empaquetado común

| Variante | ERPNext candidatos → contexto, 360 | ERPNext candidatos → contexto, 720 | Ficticio final, 360 / 720 |
|---|---:|---:|---:|
| A · BM25 iterativo | 10 → 2 | 10 → 2 | 16 / 16 |
| B · Graphify | 12 → 1 | 12 → 3 | 16 / 16 |
| C · Tipado fijo | 10 → 2 | 10 → 7 | 12 / 15 |
| D · Tipado adaptativo | 10 → 2 | 10 → 7 | 15 / 15 |
| E · Híbrido | 11 → 4 | 11 → 5 | 16 / 16 |
| F · Cadenas | 13 → 2 | 13 → 4 | 15 / 15 |
| G · Cadenas y lagunas | 13 → 2 | 13 → 4 | 15 / 15 |

La fusión E añadió un hecho completo a los candidatos de cada fuente
tipada o léxica de partida. En ERPNext, F añadió dos hechos a la unión
E. La selección común conservó menos hechos de F. G hizo búsquedas
adicionales para facetas ausentes, con la misma cobertura final que F
en ambos corpus y presupuestos. La heurística tiene acceso a vocabulario
y relaciones de código. La recuperación recibió preguntas y semillas.
La evaluación cargó la rúbrica y sus localizadores después de preparar
candidatos y contextos. Para ERPNext, los nombres de campos se
extrajeron del manifiesto histórico antes de la recuperación.

El control automático detectó un fallo en la primera versión. Un
`import` podía marcar una faceta de permiso como cubierta por el mero
nombre del módulo. En la tanda definitiva los imports siguen accesibles
como evidencia y se excluyen del detector de facetas. Se mantuvieron
las dos salidas locales iniciales y las cuatro primeras respuestas
ficticias de la implementación previa, con sus huellas en el resumen.

### Frontera local

En ERPNext con 720 tokens, C y D conservaron siete hechos completos.
Sus contextos sumaron 4.033 y 4.011 tokens respectivamente. F integrado
conservó cuatro hechos con 3.932 tokens. Su punto de compromiso es
un contexto menor y menor cobertura. G conservó los mismos cuatro
hechos y 3.932 tokens con mayor tiempo de recuperación. A 360 tokens,
E conservó cuatro hechos, el máximo observado. La frontera del resumen
considera conjuntamente hechos completos, tokens entregados y mediana
de tiempo. Su inclusión no acredita una mejora de calidad.

Cada gráfico se inicializó una vez por corpus. La compilación histórica
en frío de Graphify se reutilizó sobre los mismos 484 archivos.
Para ERPNext se midieron 1,062 s de construcción léxica, 38,807 s de
extracción Graphify y 1,211 s de carga, y 9,810 s para la construcción
tipada con el índice de navegación. La temporización local incluye
el recuento de tokens, los accesos del recuperador y la selección.
Es una corrida de desarrollo, sin ajuste estadístico de latencias.

## 3. Identidad sobre revisiones reales

Se compararon los mismos 484 archivos de ERPNext entre
`44d16fcf5e11b2a19fcb17a44df782cee697848a` y
`c40c6db67087d1766d1e64bf8e650ee941076f9d`. Cambiaron cuatro
archivos Python del corpus. Se retuvieron las 5.343 relaciones
semánticas extraídas. En 17 relaciones, una o más ocurrencias
cambiaron de posición con el mismo contenido de línea. La fórmula
histórica basada en el localizador retiró 18 IDs y añadió 18. Las
ocurrencias versionadas se registraron para cada revisión.

El cambio observado permite verificar estabilidad con desplazamiento
real. Las sustituciones semánticas con altas y bajas quedan cubiertas
por los [fixtures anteriores](../next/report.md#identidad-de-relaciones).
La estrategia de mantenimiento ensayada es reconstrucción completa
más comparación de metadatos. La reconstrucción y el cotejo medidos
sumaron 6,781 s en la corrida final. La persistencia y el mantenimiento
incremental requieren otra medición.

## 4. Sistema completo en tareas ficticias

Se ejecutaron las cuatro tareas por brazo con Haiku 4.5 y un máximo
de 720 tokens de contexto local. El lector tuvo disponible la misma
herramienta `resolve_evidence`, que verifica la procedencia de un ID
presentado sin incorporar nuevos pasajes. Se guardó la entrada de
cada llamada. Las **28 llamadas** resolvieron el ID a una ruta, un
intervalo y una revisión. Las 28 respuestas finalizaron con el
contrato JSON válido.

| Variante | Valores correctos de 16 | Hechos correctos con citas, de 16 | Tareas completas de 4 | Afirmaciones sin respaldo suficiente | Tokens reales de entrada / salida |
|---|---:|---:|---:|---:|---:|
| A · BM25 iterativo | 16 | 4 | 0 | 12 | 22.246 / 729 |
| B · Graphify | 16 | 4 | 0 | 12 | 19.020 / 697 |
| C · Tipado fijo | 16 | 5 | 0 | 11 | 17.154 / 734 |
| D · Tipado adaptativo | 16 | 4 | 0 | 12 | 17.752 / 725 |
| E · Híbrido | 16 | 6 | 0 | 10 | 22.100 / 756 |
| F · Cadenas | 14 | 4 | 0 | 12 | 22.058 / 746 |
| G · Cadenas y lagunas | 14 | 4 | 0 | 12 | 22.058 / 746 |

El lector acertó 108 valores y aportó las citas exigidas para 31
hechos. En P02, por ejemplo, el lector identificó la política de la
versión v2 y citó su documento. La rúbrica exigía además la referencia
al registro que hacía activa esa versión para North. La omisión se
contabilizó como falta de fundamentación. La medición separa la
validez de un localizador de la completitud de la prueba.

El coste de inferencia observado fue **0,168053 USD** para la tanda
de 28. Las cuatro respuestas de diagnóstico anteriores registraron
0,024980 USD adicionales. El cargo de la solicitud interrumpida queda
indeterminado. El [resumen](summary.json) conserva latencias, llamadas,
pruebas por tarea, recuentos de precisión, cobertura de anclas y
retención, y las huellas de las tandas diagnósticas.

## Decisión

Mantener BM25 iterativo, Graphify y el grafo tipado fijo como referencias
de desarrollo. E merece una ablación del paso de evidencia al lector.
El empaquetado conjunto redujo la redundancia a costa de perder hechos
en ERPNext. F y G quedan como resultados experimentales negativos para
la decisión de adopción. El próximo contraste debe evaluar si mostrar
al lector la cadena propuesta, con un ID resoluble por premisa y el
alcance de versión y compañía, mejora la cita de pruebas completas.
La reserva confirmatoria permanece cerrada y el producto definitivo
queda fuera de esta investigación.

## Reproducir

- Ejecutar `python tools/test_inv00_next.py` y
  `python tools/test_inv00_composition.py`. Ambos pasan a CI.
- Materializar [fuentes ficticias](sources.json) en un directorio con
  rutas relativas intactas. En un entorno de laboratorio instalar
  `graphifyy==0.9.129` y `tiktoken==0.12.0`. Ejecutar
  `graphify extract . --code-only` con índice ausente y dejar el
  tiempo de extracción en `graphify-cold-seconds.txt`.
- Ejecutar `tools/run_inv00_composition.py --corpus <ruta> --output <json>`
  con el Python del entorno. Para el
  [corpus ERPNext](../pilot/graphify-comparison.md#reproducir), añadir
  `--erpnext`. El argumento `--live-output` habilita el lector con
  `ANTHROPIC_API_KEY` solo para el fixture ficticio.
- `tools/check_inv00_composition_identity.py` acepta el corpus y el
  checkout de ERPNext con ambas revisiones obtenidas.
  `tools/summarize_inv00_composition.py` coteja huellas y exporta
  contadores, localizadores y argumentos de las herramientas ficticias.
