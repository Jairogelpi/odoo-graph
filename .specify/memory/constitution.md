<!--
Sync Impact Report
- Versión: plantilla inicial sin ratificar → 1.0.0 (primera constitución).
- Principios: I investigación, II Odoo nativo, III conocimiento estructurado,
  IV determinismo, V eficiencia de IA, VI control humano, VII seguridad,
  VIII trazabilidad, IX recuperación, X experiencia de usuario, XI extensibilidad,
  XII ingeniería, XIII valor empresarial y XIV desarrollo por especificaciones.
- Secciones incorporadas: misión, alcance y evidencia previa, flujo de conformidad
  y gobernanza. Se retiraron los ejemplos y marcadores del documento inicial.
- Plantillas revisadas: spec-template, plan-template y tasks-template. Spec Kit
  1.5.1.dev0 carga la constitución al ejecutar las tres skills. El plan dispone
  de Constitution Check. No se requieren cambios en las plantillas.
- Evidencia previa: investigaciones, decisiones e hipótesis de L0 a L2.1
  conservadas en su ubicación original y referenciadas para INV-00.
- Seguimiento: ningún marcador pendiente. INV-00 se gestiona como investigación separada.
-->

# Constitución de Odoograph

Odoograph es una capa de inteligencia sobre Odoo para que empleados y
empresarios comprendan, utilicen, construyan, personalicen y gobiernen sus
agentes de IA. Combina conocimiento estructurado, ejecución determinista e IA
con una experiencia visual, intuitiva, segura y eficiente. Su alcance abarca
la estructura del ERP, los procesos empresariales, los agentes, sus
dependencias y los efectos de sus acciones. La visualización de grafos, la
conversación, la generación de código y la monitorización son medios al
servicio de esas capacidades.

## Core Principles

### I. Investigación antes de implementación

- **MUST** estudiar el código fuente, las soluciones existentes, el estado del arte y
  las limitaciones reales antes de diseñar una capacidad fundamental. Cada investigación
  debe registrar fuentes y versiones, hipótesis separadas de hallazgos, entorno, pasos
  reproducibles, criterios previos de aceptación y rechazo y resultados, incluidos los negativos.
- **MUST** justificar las decisiones de arquitectura con evidencia, experimentos o comparaciones
  objetivas. Una validación de integración **MUST** incluir ejecución sobre una instalación
  real de Odoo reproducible en el entorno declarado.
- **Verificación.** El plan enlaza investigaciones fechadas y un registro de decisión que
  explica cómo se evaluó cada criterio. La evidencia distingue análisis estático, simulación
  y comportamiento observado en Odoo.

### II. Odoo nativo como fundamento

- **MUST** evaluar primero las capacidades nativas, con prioridad inicial para los agentes de
  Odoo 20, y justificar cualquier funcionalidad propia que solape con ellas.
- **MUST** priorizar mecanismos oficiales de extensión, herencia, registros, servicios y APIs.
  **MUST NOT** modificar directamente los archivos originales de Odoo. Toda integración
  privada **MUST** identificarse y contar con pruebas de compatibilidad.
- **MUST** documentar diferencias de Odoo Online, Odoo.sh y on-premise relevantes para cada
  integración. **MUST NOT** declarar compatible una combinación de versión y alojamiento sin
  evidencia de prueba para esa combinación.
- **Verificación.** El registro de decisión compara la opción nativa y la extensión propuesta.
  Una matriz por versión y alojamiento enlaza pruebas ejecutadas o indica el estado pendiente.

### III. Conocimiento estructurado como fuente de verdad

- **MUST** representar los componentes, capacidades, dependencias y procesos relevantes del ERP
  con relaciones de significado explícito. Cada nodo y relación **MUST** registrar identidad,
  versión, procedencia, evidencia disponible y estado observado, inferido, declarado o desconocido.
  Para lo desconocido se debe registrar la falta de evidencia y su alcance.
- **MUST** actualizar el conocimiento incrementalmente ante cambios relevantes. Odoo
  **MUST** seguir siendo la fuente de verdad del estado empresarial. Toda decisión basada en el
  grafo **MUST** considerar su vigencia, cobertura e incertidumbre y contrastar con Odoo cuando
  esas limitaciones puedan afectar una operación crítica.
- **Verificación.** La validación del esquema comprueba los metadatos y tipos de relación.
  Las pruebas modifican Odoo, verifican la actualización incremental y comprueban cómo la
  decisión maneja conocimiento obsoleto, parcial o desconocido.

### IV. Determinismo antes que inteligencia artificial

- **MUST** utilizar métodos deterministas cuando resuelvan correctamente la operación y
  reutilizar resultados cuyo ámbito y vigencia puedan verificarse. Se **SHOULD** valorar el
  análisis estático, la introspección, los algoritmos de grafos, las reglas verificables,
  la compilación y la recuperación estructurada.
- **MAY** emplear un modelo de lenguaje cuando aporte una capacidad sin alternativa
  equivalente más eficiente. Su salida **MUST NOT** constituir por sí sola evidencia de
  corrección ni decidir validaciones o autorizaciones críticas.
- **Verificación.** El plan compara alternativas y las pruebas confirman que la ruta
  determinista funciona sin llamadas al modelo y que la salida del modelo no sustituye los
  controles de validación y autorización.

### V. Máxima eficiencia de inteligencia artificial

- Toda funcionalidad con IA **MUST** justificar su uso, proporcionar el mínimo contexto
  suficiente y medir tokens, llamadas, latencia, coste, calidad y fiabilidad frente a una
  línea base reproducible. **MUST NOT** transmitir archivos, esquemas, historiales o resultados
  completos cuando un subconjunto baste.
- Las optimizaciones **MUST** demostrar los ahorros mediante mediciones y respetar los
  umbrales de calidad, seguridad y fiabilidad fijados en la especificación. Se **SHOULD**
  evaluar recuperación, selección de contexto, caché, reutilización, compilación y ejecución
  determinista. Toda dependencia específica de un proveedor **MUST** justificar su necesidad.
- **Verificación.** El informe reproduce cargas, configuración y método de medida, compara
  la línea base con la propuesta y registra el resultado frente a los umbrales acordados.

### VI. Control humano y soberanía del usuario

- **MUST** permitir al usuario inspeccionar cambios significativos antes de ejecutarlos.
  La propuesta debe mostrar qué cambia, por qué y sus posibles efectos. El usuario
  **MUST** poder aceptar o rechazar y, cuando la operación sea editable, modificar la propuesta.
- **MUST** vincular cada aprobación a la operación versionada y al estado relevante revisado.
  Una edición o un cambio de estado que afecte la operación **MUST** invalidar la aprobación
  y exigir una nueva. Las acciones críticas **MUST NOT** usar autorizaciones ambiguas.
  La autonomía **MUST** tener límites configurables y quedar auditada.
- **Verificación.** Los escenarios cubren inspección, aceptación, rechazo, edición en los
  casos aplicables, aprobación obsoleta y ejecución fuera de los límites configurados.

### VII. Seguridad por diseño

- **MUST** respetar los permisos efectivos de Odoo en el momento de la ejecución y aplicar
  mínimo privilegio, aislamiento entre compañías, usuarios y entornos y denegación por
  defecto ante incertidumbre relevante. **MUST NOT** elevar privilegios implícitamente.
- **MUST** tratar datos empresariales, fuentes externas y resultados de herramientas como
  entradas no confiables. Estas entradas **MUST NOT** modificar políticas ni conceder permisos.
  Las acciones de alto impacto **MUST** aplicar controles proporcionales al riesgo registrado.
- **MUST NOT** incluir secretos en grafos, prompts o trazas sin controles documentados de
  acceso, tratamiento y retención.
- **Verificación.** Las pruebas cubren separación de compañías, revocación de permisos
  antes de ejecutar, entradas que intentan alterar políticas, acciones fuera de autorización
  y tratamiento de secretos en cada destino.

### VIII. Observabilidad y trazabilidad integral

- Toda ejecución relevante **MUST** poder correlacionarse con su origen, usuario, agente,
  herramientas, operaciones y resultados observables. La traza **MUST** distinguir intención,
  acción ejecutada y efecto empresarial, y registrar errores, estados desconocidos,
  operaciones parciales y efectos secundarios.
- **MUST** minimizar la captura de datos sensibles y declarar fronteras de observabilidad.
  **MUST NOT** equiparar el éxito técnico al éxito empresarial sin evidencia del efecto,
  inventar trazas ni simular acceso al razonamiento interno del modelo.
- **Verificación.** Las pruebas reconstruyen una ejecución exitosa, una parcial y una de
  efecto desconocido, y comprueban la correlación, la protección de datos y la distinción de estados.

### IX. Versionado y recuperación verificable

- **MUST** identificar y versionar configuraciones, instrucciones, herramientas y cambios
  gestionados por Odoograph para que sean comparables y auditables.
- **MUST** detectar conflictos entre el estado aprobado y el actual, identificar antes de
  ejecutar la reversibilidad total, parcial o nula y ofrecer restauración segura cuando
  sea viable. Toda restauración o compensación **MUST** verificar las condiciones esperadas
  en el estado empresarial resultante. **MUST NOT** prometer reversibilidad universal.
- **Verificación.** Los escenarios cubren comparación de versiones, conflictos, compensación
  correcta, compensación cuyo efecto no se confirma y aviso de operación irreversible.

### X. Experiencia de usuario excepcional

- **MUST** diseñar para empleados y empresarios, con accesibilidad, coherencia, respuesta
  fluida y revelación progresiva de la complejidad. La interfaz debe permitir explorar,
  comprender, editar y controlar el sistema y explicar su estado, las acciones disponibles
  y sus consecuencias con datos fieles a la evidencia.
- La simplicidad de los productos Apple y las interfaces espaciales **MAY** servir de
  inspiración. Cada visualización espacial y animación **MUST** facilitar una tarea o comunicar
  un estado, una relación o una transformación.
- **Verificación.** Las pruebas con usuarios y tareas representativas miden comprensión,
  finalización, errores y facilidad de uso. La revisión de accesibilidad y de fidelidad de
  los datos se contrasta con los criterios fijados en la especificación.

### XI. Interoperabilidad y extensibilidad

- **MUST** usar contratos explícitos, componentes desacoplados y esquemas versionados en
  los límites de integración. Los agentes externos **MUST** integrarse mediante adaptadores
  con responsabilidades, acceso y permisos definidos.
- Se **SHOULD** favorecer estándares abiertos adecuados. El plan **MUST** justificar
  los acoplamientos a modelos, proveedores y frameworks y cualquier complejidad de extensión
  con una necesidad demostrada. Las extensiones **MUST NOT** eludir seguridad ni control humano.
- **Verificación.** Las pruebas de contrato cubren compatibilidad, entradas inválidas,
  cambios de versión y aplicación de permisos en el límite del adaptador.

### XII. Calidad de ingeniería

- **MUST** automatizar pruebas de los componentes críticos y probar integraciones en
  instalaciones reales de Odoo. Las correcciones **SHOULD** incorporar una prueba de regresión
  o registrar el impedimento y la evidencia alternativa.
- **MUST** aplicar contratos, tipado, validación de esquemas y documentación técnica.
  Las dependencias **MUST** tener beneficio demostrado. **MUST NOT** introducir duplicación,
  deuda evitable o abstracciones sin necesidad actual justificada.
- Toda migración **MUST** incluir validación y recuperación acordes al riesgo. Las operaciones
  sensibles **MUST** definir y verificar su concurrencia, idempotencia y consistencia
  transaccional. El rendimiento **MUST** medirse con cargas representativas.
- **Verificación.** La revisión comprueba resultados de pruebas de integración, regresión,
  concurrencia, reintentos, fallos parciales y recuperación según aplique, además de medidas
  de rendimiento frente a los criterios declarados.

### XIII. Diferenciación y valor empresarial demostrable

- Toda funcionalidad **MUST** identificar un usuario, un problema o capacidad útil y comparar
  el resultado con alternativas nativas y externas. La IA y la visualización **MUST** demostrar
  su contribución a ese resultado.
- Se **SHOULD** priorizar capacidades que amplíen la comprensión, modificación, control u
  optimización del ERP o reduzcan sustancialmente su coste. **MUST** medir los resultados
  pertinentes, como tiempo, errores, coste de ejecución, facilidad de uso o calidad de la decisión.
  Una funcionalidad que quede por debajo del umbral acordado **MUST** reconsiderarse,
  simplificarse o descartarse. Las afirmaciones de novedad **MUST** respaldarse con antecedentes.
- **Verificación.** La especificación declara problema, línea base, método y umbral. La evaluación
  registra resultados comparables y la decisión de mantener, ajustar o descartar la funcionalidad.

### XIV. Desarrollo dirigido por especificaciones

- Todo cambio significativo **MUST** partir de una especificación con problema, usuarios,
  requisitos, restricciones y criterios de aceptación. El plan **MUST** justificar conformidad
  constitucional y las tareas **MUST** enlazar requisitos y evidencias de cumplimiento.
- **MUST** investigar incertidumbres antes de consolidar decisiones irreversibles y conservar
  y reutilizar las investigaciones y resultados previos. **MUST NOT** implementar alcance
  sin especificar. Una desviación **MUST** tramitarse por la gobernanza y contar con aprobación humana.
- **Verificación.** La revisión recorre la cadena desde cada requisito aplicable hasta las
  tareas y su evidencia, e identifica cualquier dependencia de investigación o desviación aprobada.

## Alcance y evidencia previa

La prioridad inicial es investigar la arquitectura nativa de los agentes de Odoo 20.
La siguiente fase, **INV-00**, debe elaborar el mapa completo de puntos de integración,
con alcance, versión, evidencia y límites de observación de cada punto. Las elecciones de
framework, base de datos, lenguajes adicionales, proveedor de IA o arquitectura definitiva
**MUST** esperar a que una especificación y la evidencia pertinente las justifiquen.
Las capacidades de Odoo 20 **MUST** describirse con el alcance demostrado y las hipótesis
**MUST** mantenerse identificadas.

Las investigaciones y decisiones previas se conservan en el directorio `research/` del
workspace padre. INV-00 **MUST** contrastar su vigencia y reutilizar la evidencia aplicable.

- Arquitectura y puntos candidatos en L0,
  con ensayos en un entorno aislado y límites documentados en
  L0.1.
- Modelo de decisión de L1, resultados de
  L2 y revisión del modelo en
  L2.1.5.
- Alternativas e hipótesis de diferenciación en
  L2.1.7.

## Flujo de conformidad con Spec Kit

| Artefacto | Revisión obligatoria |
|-----------|----------------------|
| `spec.md` | **MUST** identificar la versión constitucional, derivar restricciones y criterios de aceptación de los principios aplicables y registrar hipótesis, límites de alcance y métricas de éxito. |
| `plan.md` | **MUST** evaluar los principios I–XIV en `Constitution Check` antes del diseño y tras completarlo. Para cada principio, debe registrar estado, evidencia disponible o verificación pendiente y justificación cuando no aplique. |
| `tasks.md` | **MUST** vincular las tareas de investigación, implementación y verificación con el requisito o principio que cubren. Las comprobaciones pendientes que condicionen otras tareas **MUST** figurar como dependencias. |
| Revisión del cambio | **MUST** comprobar la trazabilidad entre los tres artefactos, verificar las evidencias exigibles en la fase y registrar el resultado antes de autorizar el avance. Se **MAY** usar `/speckit-analyze` para apoyar la revisión. |

Cada revisión **MUST** identificar el artefacto y su revisión, la persona responsable, el
principio aplicable y el resultado. Los estados permitidos son conforme, pendiente,
no conforme, no aplicable con justificación y excepción aprobada. Sin evidencia, un
criterio **MUST NOT** marcarse conforme. Si la evidencia solo puede producirse en una fase
posterior, el plan **MUST** indicar el criterio, la tarea responsable y la fase en que será
exigible. Un incumplimiento o una verificación pendiente que sea exigible en la fase
**MUST** bloquear el avance hasta su resolución o hasta la aprobación de una excepción admisible.

## Governance

- **Autoridad y conflictos.** Esta constitución prevalece sobre especificaciones, planes,
  tareas, instrucciones de implementación y decisiones técnicas. La seguridad, la integridad
  empresarial, la corrección y las autorizaciones efectivas **MUST** prevalecer sobre el
  ahorro, la autonomía y las preferencias visuales. Los conflictos entre principios
  **MUST** registrarse con evidencia, alternativas y resolución aprobada por una persona
  responsable del proyecto. Si persiste un conflicto que impide verificar un requisito
  obligatorio, la decisión **MUST** quedar bloqueada hasta resolverlo.
- **Lenguaje normativo.** **MUST** y **MUST NOT** establecen obligaciones y prohibiciones.
  **SHOULD** exige una justificación documentada si se elige otra vía. **MAY** concede una
  opción sujeta a las demás reglas aplicables.
- **Excepciones.** Una desviación **MUST** registrar principio y criterio afectados, motivo,
  alternativas, alcance, riesgo, mitigación, responsable, vencimiento y criterios de cierre.
  Requiere aprobación humana previa vinculada a esa revisión del registro. Al vencer o cambiar
  su alcance, **MUST** reevaluarse antes de continuar. Una excepción **MUST NOT** eludir
  permisos efectivos ni degradar seguridad, integridad empresarial o corrección.
- **Decisiones, incertidumbre y deuda.** Cada decisión arquitectónica **MUST** tener un
  registro versionado con contexto, alternativas, evidencia, decisión y consecuencias.
  Las incertidumbres y la deuda **MUST** registrarse con impacto, responsable, plazo o
  condición de revisión y evidencia necesaria para el cierre. Los cambios y cierres
  **MUST** enlazarse a la especificación, al plan o a la decisión correspondiente.
- **Enmiendas.** La propuesta **MUST** incluir motivación, diferencias, principios y
  artefactos afectados, informe de impacto y plan de transición cuando proceda. Una persona
  responsable del proyecto **MUST** aprobar explícitamente la revisión concreta antes de
  adoptarla. El historial **MUST** conservar la versión, la fecha y la referencia de aprobación.
- **Versionado.** Se **MUST** aplicar SemVer. **MAJOR** corresponde a eliminaciones o
  redefiniciones incompatibles, **MINOR** a nuevos principios o ampliaciones compatibles
  sustantivas y **PATCH** a correcciones o aclaraciones sin cambio normativo. La fecha
  original de ratificación se conserva y cada enmienda registra su fecha de adopción.

La persona responsable del proyecto ratificó la revisión inicial 1.0.0 el
2026-12-10 mediante su aprobación explícita en el chat de Odoograph que abrió
INV-00.

**Version**: 1.0.0 | **Ratified**: 2026-12-10 | **Last Amended**: 2026-12-10
