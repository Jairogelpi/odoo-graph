# Protocolo experimental propuesto · Búsqueda, grafo y evidencia

**Estado** Borrador para prerregistro. Sin resultados medidos.
**Dependencia** INV-00.11. Congelar el corpus y resolver la autorización de
uso y redistribución antes de ejecutar. El antecedente E02 evaluó otros
brazos y otras tareas. Sus resultados y bloqueos se conservan.

## Pregunta y brazos

¿El acceso al grafo y a la recuperación selectiva aumenta la corrección
o reduce el trabajo para resolver tareas de investigación sobre Odoo?

| Brazo | Acceso |
|---|---|
| A · Convencional | Listado, búsqueda de texto y lectura de archivos sobre el corpus común. |
| B · Grafo | Herramientas de A más búsqueda de nodos, vecinos y rutas por tipo y procedencia. |
| C · Grafo y recuperación | Herramientas de B más recuperación de fragmentos de evidencias, con ID, versión, procedencia y límite, guiada por la pregunta o nodos recuperados. |

El corpus común incluye el mismo árbol Odoo autorizado, los mismos
artefactos y los mismos archivos de evidencia base en los tres brazos. A y B
pueden leer texto de evidencia con sus herramientas convencionales. Así, C
se diferencia por la recuperación y no por un corpus exclusivo. B y C usan
exactamente la misma compilación del grafo. C devuelve fragmentos con
procedencia, sin respuestas de referencia, rótulos de corrección ni resultados
del evaluador. Congelar parámetros de ranking, tamaño de fragmento, límite de
fragmentos y límites de recorrido antes de abrir la reserva.

## Población y reserva

Estratificar tareas por familia y dificultad. Incluir localización de
símbolos, dependencias cruzadas, reconstrucción de ejecución, permisos y
multicompañía, efectos y transacciones, contexto y coste, diferencias entre
versiones/alojamientos y preguntas cuya información es insuficiente.
Combinar casos positivos, negativos y contradictorios. Registrar idioma,
complejidad, número de hechos requeridos y antigüedad de la evidencia.

Separar un conjunto de desarrollo, un piloto independiente para estimar la
variabilidad y una reserva confirmatoria. Agrupar tareas por módulo, familia
de escenario y plantilla antes de dividir. Usar agrupaciones que eviten que
paráfrasis y variantes de la misma solución terminen en desarrollo y reserva.
Los hechos válidos presentes en el corpus son materia del benchmark. Sus
preguntas, respuestas, rúbricas, fixtures ocultos y resultados de ejecución
no entran en el corpus, los índices, el grafo ni la configuración de
recuperación. Revisar duplicados y fugas también en adjuntos comprimidos.

Una persona custodia la reserva fuera del repositorio público, con hashes
de las versiones antes de cualquier ejecución. Una vez cerrado el ajuste,
congela las reglas y entrega solo el enunciado al ejecutor. No se repite
una tarea de reserva para retocar prompts o recuperación. Si aparece una
fuga se excluye el bloque según una regla previa, se registra el incidente
y se usa una reserva de sustitución sellada. Publicar ejemplos de desarrollo,
rúbrica, manifiesto y resultados agregados cuando se puedan redistribuir.

## Procedimiento y comparabilidad

1. Congelar commit, imagen autorizada, edición, módulos, datos sintéticos,
   configuración de permisos, artefactos, corpus, grafo, modelo y versión
   de la API. Registrar oráculos y precios con fecha y moneda.
2. Prerregistrar contrastes A–B, B–C y A–C. Usar el piloto para dimensionar
   la reserva por potencia de las comparaciones pareadas, considerando
   estratos y agrupaciones. Como propuesta de planificación, simular
   potencia mínima del 80 % con el margen de 5 puntos porcentuales y
   corregir multiplicidad. Si el presupuesto no permite el tamaño
   preregistrado, reportar el estudio como exploratorio.
3. Ejecutar cada tarea en los tres brazos con el mismo modelo, versión,
   parámetros, instrucciones base, horizonte, máximo de llamadas,
   presupuesto de tokens y tiempo. Variar solo las descripciones y el
   conjunto de herramientas por brazo. Ofrecer un límite común de bytes
   por resultado y registrar el truncamiento. Usar un formato de respuesta
   común que exija citas y admita incertidumbre.
4. Aleatorizar el orden de los tres brazos por tarea y equilibrar los seis
   órdenes por estrato. Si se usan réplicas, fijar cuántas, emparejar la
   semilla cuando exista y registrar que el proveedor puede no ser
   determinista. Empezar cada ejecución con sesión limpia, sin memoria ni
   respuestas de otro brazo. Aislar permisos, cachés y conexiones.
5. Medir escenario frío y caliente por separado si la caché forma parte
   del estudio. Tratar el preprocesamiento de índice/grafo como coste previo,
   con tiempo, recursos y amortización separada por volumen de consultas.
   Reportar presupuesto cumplido, timeouts, caídas y reintentos. Un fallo
   del agente sigue en el denominador. Excluir interrupciones externas
   únicamente según reglas previas simétricas y conservar todas las filas.
6. Evaluar las respuestas anonimizadas y en orden aleatorio, sin brazo,
   uso ni tiempos. Usar comprobación determinista de archivos, nodos,
   símbolos o efectos cuando exista oráculo. Dos evaluadores independientes
   resuelven lo no automatizable con una rúbrica sellada. Publicar acuerdo,
   adjudicación y dispersión por familia. No usar la autoevaluación del
   agente como oráculo.

Los ejercicios con cambios requieren fixture desechable y oráculo de
antes/después. El benchmark de investigación no habilita ejecución sobre
ERP productivo. Capturar únicamente respuestas y telemetría autorizadas.

## Métricas y reglas de puntuación

| Métrica | Definición operativa |
|---|---|
| Corrección principal | Proporción de tareas satisfactorias según rúbrica. Una tarea pasa si satisface todas las condiciones obligatorias, cita resultados verificables y no contiene error material de permisos, alojamiento o efecto. En tareas sin evidencia suficiente, abstenerse correctamente es un acierto. |
| Cobertura | Hechos correctos y sustentados de la rúbrica / hechos requeridos. Registrar precisión de afirmaciones y citas, y omisiones críticas por separado. Agregar por tarea y por estrato. |
| Tokens | Entrada, salida, razonamiento y caché según el proveedor, con unidad y disponibilidad. Medir además tokens lógicos del contexto recuperado con tokenizador fijado. Registrar desconocido para valores ausentes, nunca cero ni una aproximación presentada como facturación. |
| Latencia | Tiempo de pared desde el enunciado hasta respuesta final, incluidos reintentos y esperas. Mediana e intervalo, p95, tiempo de modelo y herramientas desglosado cuando sea observable. Los timeouts se reportan explícitamente. |
| Llamadas | Modelo y herramientas por categoría, éxito/error, reintento, bytes devueltos y truncamientos. Las operaciones de preprocesamiento figuran aparte. |
| Coste | Uso medido × tabla de precios congelada cuando el proveedor lo permite, con caché y razonamiento por tarifa. Mostrar precio por intento y coste total dividido por el número de casos correctos. Si hay cero aciertos, informar denominador e incapacidad de estimar el cociente. IAP se reporta aparte como saldo agregado si no existe distribución por llamada. |
| Errores | Símbolo equivocado, ruta incorrecta, afirmación sin respaldo, alcance excesivo, permiso/efecto incorrecto, fuga del conjunto reservado, error de herramienta, formato inválido, timeout y fallo del proveedor. Contar por intento y severidad. |

## Análisis y criterio de decisión

Usar diferencias pareadas de corrección y cobertura con intervalos de
confianza, y ratios pareados o diferencias para latencia, tokens y coste.
Reagrupar por tarea y familia en el remuestreo. Informar tamaños de efecto
y ajustar los contrastes confirmatorios por Holm. Mostrar dispersión por
estrato, resultados con y sin fallos de infraestructura y análisis de
sensibilidad sin ocultar el denominador principal.

Umbrales propuestos para aprobación antes del piloto confirmatorio.
En B–A y C–B, el límite inferior del intervalo ajustado de corrección y
cobertura deberá superar −5 puntos porcentuales. Una mejora de eficiencia
requiere que el intervalo de tokens o coste sostenga una reducción de al
menos 15 % en la métrica elegida como primaria antes de abrir la reserva.
Una mejora material de corrección requiere un intervalo ajustado que excluya
cero y un tamaño de efecto preregistrado. Los errores críticos de seguridad
se examinan por separado. Si falta telemetría de facturación, no se concluye
ahorro monetario. Un resultado inconcluso queda como tal.

## Entregables de ejecución

- Manifiesto con commit, SHA-256 de corpus/índices/reserva, oráculos,
  versiones, permisos, semilla, límites, precios y plan de análisis.
- Registro por tarea, brazo y réplica con `task_id`, estrato, orden,
  modelo, `run_id`, estado, causas, tiempo, tokens observados, llamadas,
  coste disponible, citas, veredicto y puntuaciones.
- Informe con diferencias e intervalos, cobertura por estrato, errores
  críticos, casos sin evidencia, desvíos del protocolo y decisión por brazo.
- Registro de resultados brutos y negativos con acceso controlado. Las
  evidencias publicables se identifican individualmente.
