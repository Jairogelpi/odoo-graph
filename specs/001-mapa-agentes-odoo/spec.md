# Feature Specification: INV-00 · Mapa de agentes nativos de Odoo 20

**Rama** `codex/001-mapa-agentes-odoo`<br>
**Fecha** 2026-12-10<br>
**Estado** Investigación especificada<br>
**Constitución** [1.0.0 ratificada](../../.specify/memory/constitution.md)

## User Scenarios & Testing

### US1 · Entender el recorrido del agente (P1)

El equipo de Odoograph necesita saber qué componentes intervienen cuando se
configura un agente, recibe una petición, consulta fuentes, usa una herramienta,
solicita confirmación y produce un resultado. Esto permite evaluar qué capacidades
pueden apoyarse en Odoo y dónde hace falta investigar más.

- Dada una entrada por chat, automatización, acción de servidor, MCP, campo IA
  o un canal opcional, el lector puede seguir sus componentes y determinar dónde
  empiezan y terminan el acceso a datos, la inferencia y la ejecución.
- Cuando una ruta carece de sesión o de evidencia sobre los efectos, el mapa
  identifica esa limitación y la prueba necesaria para resolverla.

### US2 · Evaluar puntos de integración (P2)

La persona responsable del proyecto necesita distinguir mecanismos documentados
de componentes internos para decidir qué merece pruebas de compatibilidad.

- Dado un punto del mapa, el lector puede identificar su versión, finalidad,
  alcance, identidad de ejecución cuando conste, evidencia y límite de cobertura.
- Ante confirmación ausente, error parcial, datos fuera de la cobertura o una
  modalidad sin probar, el lector puede identificar qué afirmaciones siguen abiertas.

### US3 · Reproducir el entorno y consultar todos sus addons (P1)

El equipo necesita identificar los addons de la instalación de referencia,
incluidos los que tienen código disponible y todavía no están instalados o
registrados en la base.

- Dado un nombre técnico, el catálogo devuelve su estado en la base, la
  procedencia del código, la ruta resuelta por Odoo y las dependencias declaradas
  cuando existen.
- Dado un addon con código, el índice permite localizar sus declaraciones de
  modelos, métodos, rutas e interfaces de extensión, y muestra las limitaciones
  del análisis estático.

### US4 · Entender el contexto, la recuperación y el consumo (P2)

El equipo necesita saber qué información prepara cada vía, dónde se procesa
y qué señales permiten comparar su coste sin ejecutar inferencia real.

- Dada una entrada, el mapa identifica los datos que entran al modelo,
  sus fuentes, controles y persistencia.
- Dada una llamada, el mapa distingue los recuentos de laboratorio,
  el saldo de IAP y la telemetría necesaria para atribuir el consumo.

### US5 · Entender las herramientas y sus efectos (P1)

El equipo necesita distinguir qué puede hacer cada herramienta, quién puede
invocarla, qué controles median y qué cambia directa o indirectamente. Esto
permite separar una lectura, una propuesta, una escritura confirmada, una
automatización futura y un efecto en un sistema externo.

- Dada una herramienta configurada, el lector identifica su productor,
  exposición por agente/MCP, permisos, confirmación, persistencia y clase de
  efecto directo.
- Dada una ejecución, el lector distingue el resultado devuelto, los cambios
  ORM, las llamadas externas, los efectos diferidos y las consecuencias que
  dependen del modelo o de la automatización configurados.
- Dado un método fuente no configurado, el lector distingue código disponible
  de capacidad efectiva de la base.

### US6 · Entender seguridad y autorización (P1)

El responsable técnico necesita conocer qué identidad ejecuta cada ruta, qué
controles aplican y dónde termina la evidencia, para evaluar el riesgo de
agentes, automatizaciones y clientes MCP sin asumir que una confirmación o un
permiso cubren todas las superficies.

- Dada una ruta de ejecución, el lector puede consultar principal, usuario,
  compañía, ACL/regla/grupo y momento de revalidación cuando consten.
- Dada una operación, el lector distingue permisos de modelo, permisos del
  registro, grupo de acción, confirmación y contexto de compañía.
- Dada una superficie externa o pública, el mapa identifica datos que pueden
  cruzar la frontera, controles verificados y límites sin prueba.

La historia US2 se materializa en INV-00.08 con un catálogo consultable.
Cada punto explicita qué operaciones puede ejercer Odoograph y la evidencia
que respalda cada afirmación.

### Edge Cases

- Automatizaciones y llamadas externas sin confirmación interactiva.
- Acciones directas sin sesión persistida y resultados cuya escritura ocurre fuera de una herramienta.
- Referencias históricas que discrepan del código actual o mezclan un proveedor simulado con inferencia real.
- Complementos opcionales presentes en el código y ausentes de la base verificada.
- Rutas públicas, invitados, claves revocadas, cambios de compañía y acciones cuya pertenencia a grupo modifica su visibilidad.

## Requirements

### Functional Requirements

- **FR-001.** Inventariar y relacionar agentes, instrucciones, habilidades,
  sesiones, fuentes, eventos, herramientas, permisos y resultados en el entorno de estudio.
- **FR-002.** Documentar las entradas y vías de ejecución de US1 y los puntos
  donde difieren su contexto, confirmación, persistencia y observabilidad.
- **FR-003.** Registrar cada punto con identificador estable, compilación,
  procedencia, evidencia, tipo de integración, alcance y límite. Distinguir
  validación actual, ejecución histórica, análisis estático y evidencia pendiente.
- **FR-004.** Reutilizar estudios previos, conservar resultados negativos y
  acotar toda afirmación de compatibilidad por versión y modalidad.
- **FR-005.** Realizar comprobaciones actuales y conservar pasos de
  reproducción. La entrega comprende documentación y evidencia; no modifica
  módulos. Quedan fuera la elección de una arquitectura definitiva y las
  compras. Las llamadas a proveedores quedan excluidas salvo el turno de
  inferencia IAP real ya autorizado para INV-00.04/00.05, condicionado a saldo
  existente. Las comprobaciones de escritura usan datos sintéticos en un
  laboratorio aislado y se revierten o limpian; no alteran datos empresariales.
- **FR-006.** Caracterizar la instalación de referencia y cruzar el catálogo
  de la base con todas las raíces de addons que examina Odoo. Indexar las
  declaraciones estáticas que estén disponibles, conservar la procedencia y
  registrar divergencias y errores de extracción.
- **FR-007.** Trazar un turno nativo desde el mensaje hasta el resultado
  empresarial. Correlacionar fuente, herramienta, estado de sesión, decisión de
  confirmación, identidad efectiva y valor de negocio en un ensayo controlado.
- **FR-008.** Construir un grafo consultable de addons y del sistema de
  agentes, con nodos y relaciones tipadas e identificadas. Registrar para cada
  relación la compilación, la procedencia y si se declaró, registró, configuró
  u observó durante un ensayo.
- **FR-009.** Reconstruir en un grafo dinámico los recorridos observados de
  chat, despacho de herramientas, automatización por cambio de registro y
  automatización programada. Enlazar cada paso con su traza y su contexto.
- **FR-010.** Caracterizar la composición y el almacenamiento del contexto,
  la indexación y recuperación de fuentes, las fronteras de inferencia y
  los costes observables. Identificar oportunidades medibles de optimización.
- **FR-011.** Catalogar las herramientas configuradas y separar los métodos
  fuente que no están activos. Para cada herramienta, registrar exposición,
  productor, entradas/salidas, permisos y compañía, confirmación, escrituras
  directas, cambios de contexto/sesión/interfaz, llamadas externas, efectos
  indirectos o diferidos, límites transaccionales, idempotencia observable y
  evidencia estática o dinámica. No inferir el efecto de hooks arbitrarios
  sin una traza del modelo y configuración concretos.
- **FR-012.** Construir una matriz de seguridad por principal y ruta. Registrar
  identidad efectiva, grupos, acceso a modelo y registro, compañía, elevación
  sudo, confirmación, revalidación, exposición pública/MCP, egress y evidencia.
  Clasificar superficies de riesgo y cobertura no verificada sin presentar una
  caracterización arquitectónica como pentest ni atribuir vulnerabilidades no
  demostradas.

- **FR-013.** Entregar el catálogo de INV-00.08 con identificador, símbolo,
  clase de contrato, capacidad de observar, extender, modificar, interceptar
  y bloquear, límite de alojamiento y referencias verificables.

### Key Entities

- **Ruta.** Entrada, identidad y secuencia de componentes hasta el efecto observable.
- **Punto de integración.** Superficie candidata o frontera observada en una o más rutas.
- **Evidencia.** Fuente identificable con versión, método, resultado y limitaciones.
- **Incertidumbre.** Afirmación pendiente con criterio de verificación.
- **Herramienta.** Registro configurado, productor, contrato, exposición y nivel de evidencia.
- **Efecto.** Consecuencia directa, indirecta, externa, persistente, de contexto o de interfaz, con sus controles.
- **Principal.** Usuario, invitado, automatización o cliente OAuth cuya identidad determina las autorizaciones de una ruta.
- **Control.** ACL/regla de registro, grupo de acción, compañía, confirmación, token o comprobación de ejecución asociada a una frontera concreta.
- **Superficie de riesgo.** Condición observable que puede afectar confidencialidad, integridad o disponibilidad, con control y límite de prueba.

## Success Criteria

### Measurable Outcomes

- **SC-001.** Las seis familias de entrada de US1 figuran en el mapa con su ruta
  y estado. Una persona revisora puede seguir cada ruta sin adivinar dependencias.
- **SC-002.** Todos los puntos tienen identificador, fuente, clasificación y
  límite. Las conclusiones sobre el entorno actual citan el resultado de al
  menos una consulta al servicio y una comprobación de metadatos de laboratorio.
- **SC-003.** Las afirmaciones refutadas o pendientes tienen una explicación y,
  cuando procede, un criterio de cierre. La entrega distingue Docker local,
  Odoo.sh y Odoo Online y documenta qué alcance se verificó.
- **SC-004.** La especificación, el plan, las tareas y el mapa permiten seguir
  requisitos y evidencias conforme a la constitución. Los archivos de esta
  fase se limitan a documentación e instrumentos de investigación.
- **SC-005.** Los totales del catálogo se reconcilian con los estados de la
  base y las rutas de addons. Cada addon con código tiene una entrada en el
  índice estático y cada discrepancia queda identificada.
- **SC-006.** La traza muestra el valor antes de aprobar y el efecto observado
  en Odoo después de aprobar. Un control de revocación durante la confirmación
  verifica el rechazo y la conservación del valor original.
- **SC-007.** Una consulta por agente devuelve entradas configuradas,
  habilidades y herramientas. Una consulta por ejecución devuelve identidad,
  herramienta y efecto o denegación. Todos los extremos y evidencias del
  grafo resuelven a nodos o archivos existentes.
- **SC-008.** El grafo dinámico devuelve recorridos continuos desde el disparo
  hasta el resultado. Los casos con efecto enlazan la herramienta y el valor
  verificado. Los casos denegados identifican el control y muestran el
  valor conservado. Las rutas adicionales indican el alcance de su evidencia.
- **SC-009.** El mapa relaciona entradas, datos, persistencia, recuperación y
  destinos con código y evidencias consultables. Distingue las rondas
  verificadas con transporte simulado del consumo efectivo y propone métricas
  para comparar las opciones de optimización.
- **SC-010.** Las 41 herramientas configuradas de inv00_lab se reconcilian con
  su productor y sus indicadores AI/MCP; los métodos solo presentes en código
  se identifican por estado del addon. Cada herramienta tiene una clase de
  efecto, condición de acceso/confirmación, persistencia y nivel de evidencia.
  La tabla separa método leído de efecto observado y explicita escrituras MCP,
  egress/coste, efectos diferidos y consecuencias dependientes del modelo.
- **SC-011.** Existe una matriz JSON válida y un informe navegable que cubren
  configuración, chat, escritura de herramientas, acciones de servidor,
  automatización, subagente, invitado y MCP. Cada control separa evidencia
  estática, prueba nativa y escenario no ejecutado; los casos verificados
  incluyen denegación, revocación entre propuesta y ejecución, cambio de
  compañía, consentimiento/revocación OAuth y acceso de invitado.

- **SC-012.** El catálogo cubre PI-01 a PI-24. Cada punto referencia evidencias
  existentes y permite consultar cinco capacidades por separado. Los
  resultados de laboratorio y las capacidades documentales son identificables
  por su evidencia y su contrato.

## Assumptions

- El mapa de recorridos se centra en el ciclo agéntico. El inventario
  estructural considera todos los addons de la instalación Enterprise local.
- Las pruebas previas con transporte simulado en Odoo real son evidencia del
  recorrido ejercitado. La selección de una herramienta y la recuperación con
  IAP real se documentan aparte de las trazas de confirmación simuladas.
- La matriz de INV-00.07 caracteriza la compilación local y los ensayos descritos;
  no certifica seguridad de todos los addons, configuraciones de clientes,
  alojamientos ni proveedores externos.
