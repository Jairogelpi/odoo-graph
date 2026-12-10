# INV-00.11 · Recuperación activa y evidencia

## Especificación

**Referencia aceptada** `c1504d15ae82cb4e57d3c44d8d1c0c9fbb81b853`.
La constitución 1.0.0 y el [protocolo de auditoría](../audit/benchmark.md)
rigen la investigación. Se preservan las pruebas fallidas, abstenciones,
costes y limitaciones de los pilotos anteriores.

**Hipótesis principal.** En tareas complejas sobre Odoo, recuperar
activamente relaciones semánticas y evidencia verificable aumenta la
corrección con citas frente a la búsqueda convencional y los grafos
genéricos. La unidad de evaluación es la tarea. Los hechos de una tarea
son medidas secundarias dependientes.

La fase de desarrollo usa un corpus sintético de autoría propia y los
484 archivos públicos de ERPNext de la referencia. Los resultados
observados en desarrollo describen esos corpus y configuraciones.

## Plan y requisitos verificables

| ID | Investigación | Comprobación |
|---|---|---|
| R01 | Contrato y rúbrica | JSON validado en origen y localmente, tipos estrictos, equivalencias congeladas, citas observadas y conjuntos alternativos de evidencia. |
| R02 | Selección de herramientas | Auditar las trazas antiguas. Registrar primera consulta, secuencia, exposición, omisión, error y coste en una intervención controlada. |
| R03 | Activación | Voluntaria, guiada por una instrucción sobre cuándo consultar y automática antes de inferir. Modelo, tareas y límites iguales. Las consultas automáticas consumen el mismo cupo. |
| R04 | Referencia convencional | Índice léxico con BM25, lectura en ventanas, expansión con identificadores de los pasajes e iteración. Aceptación mediante métricas con el mismo corpus y empaquetado. |
| R05 | Graphify y Odoograph | Comparar adaptadores fijados, con índices residentes y con coste de inicialización observado desde corpus. Presentar construcción y consulta por separado. |
| R06 | Tareas de varias relaciones | Exigir evidencia separada de módulo, método, herramienta, permiso, resultado y efecto. Incluir éxito, revocación, efecto externo sin confirmar y evidencia insuficiente. |
| R07 | Recorrido adaptativo | Priorizar por pertinencia y novedad y detenerse por trabajo o agotamiento de candidatos. Comparar con profundidad fija sobre el mismo grafo. |
| R08 | Precisión y cobertura | Contar anclas antes y después de empaquetar, precisión de pasajes según la rúbrica y cobertura completa por hecho. Conservar truncamientos, errores y candidatos sin etiquetar. |
| R09 | Identidad de relaciones | Separar identidad semántica, ocurrencia de evidencia y revisión. Probar desplazamiento, cambio de destino, eliminación y duplicación. |
| R10 | Confirmación Odoo | Congelar autorizaciones, corpus común, versiones, tareas reservadas, oráculos y plan estadístico antes de liberar la reserva. |

### Contrastes de desarrollo

1. **Activación.** Las seis tareas del piloto sintético se reutilizan
   para diagnosticar la no selección. Se agregan cuatro tareas de varias
   relaciones con evidencias en documentos separados. Por tarea, cada
   política recibe la misma pregunta, el mismo catálogo de herramientas,
   como máximo cinco respuestas del modelo y ocho consultas totales,
   incluido el prefetch de la política automática. Se reserva la última
   respuesta para el contrato final y se admite una consulta por
   respuesta del modelo. Se registran por
   separado consultas del modelo y consultas del ejecutor. El resultado
   histórico queda intacto. Los cambios de formato e instrucción frente
   al piloto antiguo impiden atribuirle causalmente diferencias con
   ese piloto. Entre las tres políticas nuevas se mantiene la rúbrica.
2. **Recuperación.** Sobre las seis preguntas ERPNext ya vistas,
   comparar referencia léxica, Graphify, grafo tipado con profundidad
   fija y grafo tipado adaptativo. Usar tres oportunidades de consulta
   como máximo, retener hasta 120 localizadores distintos y entregar
   hasta nueve pasajes en 4.800 bytes mediante un empaquetador común.
   Las búsquedas pueden agotar candidatos antes del límite. El grafo
   adaptativo tiene un límite de trabajo explícito. Registrar el trabajo
   real de cada método, pues una consulta no representa la misma unidad
   interna en todos los índices. Se miden localizadores, sin inferencia
   sobre ERPNext en este contraste.
3. **Arranque.** Medir construcción desde una copia exacta sin índice
   y carga de índice serializado cuando proceda. El escenario residente
   excluye construcción, carga e importación inicial. El coste frío de
   la primera consulta suma la construcción o carga pertinente y su
   latencia correspondiente. Registrar número de repeticiones y
   distinguir el tiempo de proceso de la caché del sistema operativo.
4. **Identidad.** Un ID de relación identifica una afirmación tipada
   dentro de un espacio de nombres. Un ID de evidencia identifica su
   localización versionada. Dos ocurrencias pueden respaldar una
   relación. Un cambio de destino genera una relación nueva y un
   renombrado queda como cambio hasta que exista una correspondencia
   comprobada. La prueba conserva la fórmula de `c1504d1` como control.

### Constitución

I–V quedan sustentados para este desarrollo por el protocolo, las
comparaciones reproducibles y la trazabilidad de la rúbrica. La
evaluación nativa real de I, II y V corresponde a R10. VI y VII se
aplican mediante operaciones de solo lectura y control de procedencia.
VIII, IX y XII se revisan con métricas, hashes, pruebas de integridad
y desplazamiento. X corresponde a una fase de interfaz posterior.
XI exige conservar las versiones y límites de los adaptadores. XIII
requiere el contraste confirmatorio. XIV se revisa con la matriz de
requisitos, pruebas e informe de esta extensión de INV-00.11.

## Tareas reservadas y decisión confirmatoria

| Familia | Relaciones que debe cruzar la tarea | Oráculo exigido |
|---|---|---|
| Ejecución | disparador → addon → método → servicio → herramienta | Código versionado y traza con identidad y entorno |
| Permisos | usuario → grupo → compañía → registro → resultado | Configuración con prueba positiva y negativa |
| Efecto empresarial | plan → revisión → confirmación → escritura → persistencia | Estado inicial y final en fixture desechable |
| Efecto externo | herramienta → cola → aceptación → entrega o fallo | IDs enlazados, estado de proveedor y límites de observación |
| Vigencia | versión → modificación de código → relación → evidencia actual | Difusión controlada de dos revisiones y comparación semántica |
| Evidencia incompleta | capacidades iguales en otros módulos, instalaciones o compañías | Prueba del alcance y abstención tipada cuando falte el hecho |

Congelar el árbol autorizado de Odoo y las versiones de los addons,
los manifiestos de evidencia y permiso de uso por entorno y proveedor.
Separar entrenamiento, estimación de variabilidad y reserva mediante
grupos de familia, módulos y plantilla. Un custodio independiente
mantiene la reserva y el oráculo fuera del repositorio y entrega
enunciados aislados al evaluador después de fijar la configuración.
El manifiesto de reserva puede exponer hashes y recuentos, mientras
el contenido permanece en el almacén autorizado.

Contrastes primarios pareados de Odoograph frente a la referencia
convencional y frente a Graphify, con éxito completo sustentado como
variable primaria. Estimar el tamaño usando un piloto separado, potencia
objetivo 80 %, mejora mínima absoluta de 5 puntos y ajuste Holm de los
dos contrastes. Remuestrear por familia y tarea. Bloquear el avance
ante un error crítico de permiso o efecto. Medir cobertura y precisión
de hechos, tokens, latencia, consultas, coste y errores como variables
secundarias. Reservar un único examen de resultados al final del
horizonte fijado. Registrar por separado escenarios residente y de
arranque. Las tareas fallidas permanecen en el denominador.

**Dependencia de R10.** Se requiere la ubicación de un corpus autorizado y
la designación de un custodio de reserva. La autorización del código
para uso local y la autorización para enviarlo a un proveedor se
registran de forma independiente. La preparación metodológica queda en
este documento. El ensayo confirmatorio se abre tras satisfacer ambas
dependencias y fijar el tamaño de muestra.
