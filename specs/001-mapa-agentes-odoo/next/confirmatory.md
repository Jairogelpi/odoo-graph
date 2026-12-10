# Preparación de la validación confirmatoria sobre Odoo

## Corpus y reserva

El custodio registra la edición, revisión, lista de addons, imagen y
configuración de cada instalación evaluada. El manifiesto de corpus
enumera por archivo el hash, origen, revisión, clase de evidencia y
permisos de uso local, procesamiento remoto y redistribución. El conjunto
disponible para el modelo incluye solo artefactos autorizados para la
ruta de procesamiento elegida. Los tres brazos tienen acceso al mismo
texto base. Los grafos se construyen sobre ese conjunto y registran
los localizadores de origen.

El custodio mantiene cifrados fuera del repositorio tres lotes separados
por grupo de módulos y familia de escenario.

| Lote | Uso | Acceso antes de congelar el ejecutor |
|---|---|---|
| Desarrollo | Diseñar herramientas, empaquetado y rúbrica | Enunciados y oráculos abiertos |
| Calibración independiente | Estimar discordancias pareadas, dispersión y fallos | Solo al equipo de medición, una vez congelado el ajuste inicial |
| Reserva confirmatoria y suplentes | Medir el efecto tras fijar los umbrales y n | Solo al custodio |

Cada tarea asocia un enunciado con una revisión y un entorno. Cada hecho
define tipo, equivalencias finitas, alcance, evidencia suficiente y
obligatoriedad. Los oráculos para permisos deben incluir el actor y la
compañía y registrar los caminos permitidos y denegados. Los efectos
persistentes deben tener un oráculo previo y posterior con el mismo ID
de revisión. La aceptación de una llamada externa y su efecto final son
hechos distintos. Dos evaluadores validan la rúbrica y los hechos cuyo
oráculo requiere juicio. El formato de
[desarrollo](development.json) se puede reutilizar en el almacén sellado.

Las referencias exactas de método se incluyen en el enunciado únicamente
si forman parte de la pregunta de investigación habitual. El evaluador
oculta las rutas, sucesores, alias de la rúbrica y IDs de evidencia
esperados. Un control de fugas revisa duplicados por familia, similitud de
preguntas y presencia de términos del oráculo en índices auxiliares con
respuestas precalculadas.

## Ejecución y análisis

1. Fijar una combinación autorizada de modelo y proveedor, tokenizador,
   temperatura, política de activación, presupuesto total de lectura
   e inferencia, máximo de consultas, tamaño del contexto y tiempo
   límite. La comparación principal cruza referencia léxica iterativa,
   Graphify y Odoograph. Los dos grafos conservan la misma política de
   activación. La sensibilidad de la activación se mide aparte.
2. Ejecutar en caliente con los índices residentes y medir el escenario
   de arranque con un proceso desechable y el mismo límite de recursos.
   Registrar construcción, carga, tiempo hasta la primera respuesta y
   tiempo por consulta posterior. Incluir la construcción de la
   referencia léxica. Si se usa un índice persistido, registrar ese
   escenario independiente del arranque desde corpus.
3. Las tareas cuya respuesta dependa de un cambio de estado consultan
   la evidencia generada en una instalación desechable, antes y después
   de la acción autorizada. El agente de evaluación recibe acceso de
   solo lectura al corpus y a la evidencia autorizada.
4. Con el lote de calibración, simular el diseño pareado por estrato
   usando frecuencias de discordancia y variación entre familias. Elegir
   el menor número de grupos que alcance 80 % de potencia para detectar
   la mejora de 5 puntos fijada en el [protocolo](protocol.md) tras
   ajuste Holm. Fijar el número de réplicas, semillas y reglas de
   infraestructura antes de abrir la reserva. Si el diseño no alcanza
   esa potencia dentro del presupuesto, reportar la medición como
   exploratoria.
5. Evaluar primero éxito completo con citas verificables. Informar los
   dos contrastes pareados, intervalos y guardas por error crítico.
   Conservar fallos de contrato, de infraestructura, de herramientas,
   de alcance, de permisos y de efectos en los resultados por intento.
   Registrar denominadores para cada métrica y para cada escenario de
   arranque. Mantener el análisis exploratorio separado del confirmatorio.

## Registro de preparación

| Evidencia | Estado |
|---|---|
| Protocolo pareado, unidad de análisis, guardas y regla de decisión | Definidos en [protocolo](protocol.md) |
| Formato de tarea, equivalencias y evidencia conjuntiva | Probados con [desarrollo sintético](development.json) |
| Corpus Odoo con autorización de uso y ámbito de tratamiento | Pendiente |
| Custodio y sellado de lotes con huellas verificables | Pendiente |
| Calibración independiente, cálculo de tamaño y congelación | Dependientes del corpus y de los lotes |
| Ejecución confirmatoria | Pendiente |
