# Auditoría independiente de INV-00

**Revisión** `337e38d597d93b6436937ae02c7b0562ced09d8e` · **Fecha** 2026-12-10

**Decisión** **Continuar INV-00.** Se acepta como base el mapa local de
INV-00.01 a INV-00.08 dentro de sus escenarios comprobados. El cierre
fundacional y el GO de capacidades críticas requieren las pruebas,
revisiones y decisiones indicadas abajo.

Se examinó una exportación exacta de Git y se regeneraron ambos grafos en
una copia temporal. La auditoría contrastó los artefactos con la constitución
1.0.0, el encargo fundacional y los antecedentes disponibles. El alcance fue
documental y de comprobación de integridad. Las llamadas IAP, los entornos
remotos y los ensayos funcionales realizados anteriormente se evaluaron
con sus registros existentes. Se conservó íntegro el commit auditado.

## Resultados principales

- **46 de 47 tareas registradas** están marcadas. T015 sigue abierta. La
  cifra describe la ejecución del plan registrado, cuyo alcance es más
  estrecho que el encargo fundacional. La
  [concordancia](foundation-crosswalk.md) cubre las 12 historias originales y
  los 14 principios. Los trabajos de versionado, experiencia visual,
  validación integral y viabilidad están especificados en
  [INV-00.09 a INV-00.12](remaining-phases.md).
- **24 puntos, 120 dimensiones.** El catálogo del commit contiene 78
  descripciones y 42 valores nulos, con evidencia de grupo por punto.
  La [matriz auditada](capacities.json) examina cada dimensión. El respaldo
  principal de 46 es dinámico y acotado, 4 histórico, 17 estático, 8
  documental, 1 inferido y 44 carecen de prueba de esa capacidad. La
  clasificación no equivale a certificar integraciones de Odoograph.
- **Integridad estructural comprobada.** Los grafos no tienen nodos
  duplicados ni extremos huérfanos. Resolví los 4.897 selectores del
  semántico y los 11 del dinámico con la convención de cada artefacto.
  Ambos regeneran el mismo contenido JSON. La copia semántica difiere
  en serialización. El grafo dinámico también coincide byte a byte.
  Las 19 rutas de fuente de la matriz de seguridad se resuelven en el
  índice estático. El símbolo de prueba de portal está presente. El
  extracto público no acredita su ejecución de forma individual.
  [Verificación](verification.json).
- **Los ensayos positivos y negativos mantienen su alcance.** E27
  acredita recuperación IAP real y lectura. E31 acredita selección remota,
  una confirmación desde Shell y una escritura sintética verificada por
  SQL. E30 conserva el intento que no llegó a confirmación. E7 conserva
  un brazo nativo bloqueado y una hipótesis inconclusa. Ninguno mide
  causalmente el valor del grafo. [Índice de evidencias](evidence-index.md).

## Hallazgos y acciones

Alta compromete el cierre, una afirmación crítica o la publicación sin
revisión. Media limita cobertura, portabilidad o reproducibilidad. Baja
afecta formato o mantenimiento sin cambiar el resultado comprobado.

| ID | Gravedad | Hallazgo y evidencia | Acción correctiva y condición de cierre |
|---|---|---|---|
| A01 | Alta | La especificación del commit tiene seis historias, 13 FR y 12 SC. Reduce o deja sin criterio dedicado la restauración, la arquitectura visual, la reutilización evaluada y la viabilidad por capacidad. [Concordancia](foundation-crosswalk.md). | Aceptar y enlazar S09–S12. Añadir referencias de alcance fundacional en la próxima revisión de Spec Kit. Revisor: responsable del proyecto. |
| A02 | Alta | T045–T047 entregaron el catálogo. Las 120 dimensiones carecían de evidencia propia y mezclaban mecanismo, posibilidad, control y ejecución bajo el mismo punto. Ejemplo: PI-09 acredita lectura MCP, mientras la escritura MCP se deriva de configuración y fuente. [Catálogo original](../integration/catalog.json). | Importar la [matriz auditada](capacities.json) como criterio de revisión. Para promover una dimensión a demostrada declarar objeto, modalidad, identidad, oráculo y resultado. Dueño: arquitectura y responsable de pruebas. |
| A03 | Alta | T015 no está cerrada. La prueba Online E33 usa la demo y una sesión web administrativa, y registra 401 sin credencial MCP. E26 prueba SSH/ORM en Odoo.sh y saldo 0, sin turno. [Seguimiento](../compatibility/follow-up.json) · [Preflight](../dynamic/iap-preflight.json). | Ejecutar la matriz mínima por modalidad en entornos autorizados. Si faltan planes, permisos o canales, dejar la capacidad como condicionada o descartada en S12. |
| A04 | Alta | E31 usó el transporte síncrono, el método nativo de reanudación desde Shell y una guardia en memoria para acotar un único cambio. E27 usó recuperación IAP y solo lectura. Las pruebas HTTP E15/E23 simularon al proveedor. No hay un mismo turno auditado que reúna RAG real, confirmación HTTP, callback público autenticado y efecto. [E31](../dynamic/iap-confirmed-turn.json). | Mantener estas evidencias separadas. S11 solo añade una prueba conjunta si se pretende acreditar ese recorrido crítico como capacidad soportada. |
| A05 | Alta | La publicación conserva inventarios y contratos derivados de Odoo Enterprise. La presencia pública y la ausencia de secretos detectados no acreditan el permiso de redistribución. No consta una decisión por archivo en el commit. [Revisión de publicación](#seguridad-y-redistribución). | Responsable de publicación revisa procedencia y autorización por ruta. Mantener en revisión los derivados dudosos antes de una nueva publicación. |
| A06 | Alta | E22 informa recuperación en un corpus pequeño, E27/E31 muestran selección en escenarios distintos y el saldo IAP es agregado. E02 compara otros brazos y conserva resultados negativos e inconclusos. No hay estimación comparable de beneficio del grafo. | Prerregistrar y ejecutar el [benchmark de reserva](benchmark.md). S12 usa diferencias, incertidumbre y errores para decidir, sin generalizar resultados previos. |
| A07 | Media | Identidades de nodo únicas y referencias resolubles. Las aristas carecen de ID explícito. En el semántico hay 30 ternas origen/relación/destino repetidas, con entradas completas distintas. Hay 1.447 selectores JSON heredados en el semántico y 7 en el dinámico. [Verificación](verification.json). | Añadir identidad estable de relación con ámbito y procedencia, documentar o migrar selectores a esquema verificable y conservar relaciones justificadamente múltiples. |
| A08 | Media | El grafo semántico expone tres ejecuciones, entre ellas confirmación, revocación y lectura MCP. El dinámico tiene doce recorridos, incluido E31. La consulta semántica no obtiene automáticamente las otras trazas. Los dos grafos tienen una versión global, que por sí sola no distingue las bases y configuraciones de los ensayos. | Introducir referencias cruzadas por ejecución, versión y fixture. Comprobar específicamente que E31 y los casos no compartidos se puedan encontrar desde sus herramientas y puntos de integración. |
| A09 | Media | Regenerar los grafos usa capturas del commit. Repetir su adquisición exige una imagen licenciada y las bases o fixtures correspondientes. E4/E5/E7/E8 referencian evidencia fuera del clon. E28/E31 conservan resultados y método resumido, sin un transcript primario completo o el runner exacto en el commit. | Manifiesto de evidencia con hashes, acceso, receta de fixture y reglas de redacción. Priorizar importación autorizada o referencia con digest de los archivos existentes. Evitar repetir un ensayo por carencia de un enlace. |
| A10 | Media | El inventario incluye addons propios y terceros. E5 depende de `inv01_ai_intercept` y E31 de configuración de laboratorio. No se puede transferir el alcance completo de esos ensayos a una instalación nativa limpia. | Registrar módulo, versión, huella y modo de instrumentación por caso. Comparar nativo, fixture y extensión solamente para afirmaciones que cambien una decisión de diseño. |
| A11 | Media | El commit no contiene fichero de licencia ni de avisos de terceros en la raíz y registra Spec Kit 1.5.1.dev0. El upstream de Spec Kit identifica una licencia MIT. La procedencia exacta y los avisos de cada componente incorporado no se han cerrado. | Correlacionar la versión instalada con el upstream, conservar los avisos aplicables y declarar titularidad/licencia propia por separado de datos derivados. [Licencia de Spec Kit](https://github.com/github/spec-kit/blob/main/LICENSE). |
| A12 | Baja | Ambos generadores pasan. El JSON semántico publicado está expandido y su generador emite formato compacto. El contenido parseado es idéntico. [Verificación](verification.json). | Fijar serialización canónica cuando se adopte la puerta C5. No cambiar el commit auditado para normalizarlo. |

No apareció un hallazgo crítico confirmado en los controles ejecutados.
La gravedad alta de A05 refleja la autorización pendiente de acreditar,
sin declarar que el repositorio contenga una copia íntegra de Enterprise
ni que exista una infracción confirmada.

## Dependencias de laboratorio y calidad de reproducción

| Evidencia | Dependencia y alcance |
|---|---|
| E2/E14/E16/E17/E24 | En el catálogo 1.615 addons proceden del volumen de Odoo y 19 del volumen extra. Solo `inv00_lab` consta instalado entre esos 19. `decision_lab` figura desinstalado y otros 17 carecen de fila de instalación. El addon instalado define capacidades experimentales y contiene una guardia de inferencia que se activa en ensayos. Su presencia no implica que la guardia estuviera activa en E27/E31. El conjunto de modelos, acciones, grupos y registros web pertenece a ese entorno. |
| E4/E5/E7/E8 | Antecedentes externos con instrumentación y entornos distintos. E5 se apoyó en `inv01_ai_intercept` y proveedor simulado. Los ensayos de IR y versionado previo no prueban comportamiento nativo sin addons. |
| E13/E15/E18/E19/E23 | Bases desechables, categorías/contactos sintéticos, permisos preparados y simulación de proveedor. El worker de E19 y la comprobación SQL son reales. E23 también usa acciones sintéticas y receptor HTTP local para efectos y transacciones. |
| E27/E30/E31 | Base de referencia, saldo disponible y fixtures. E31 limita catálogo y argumentos, usa respuesta IAP real y SQL independiente. La recuperación de fuente real se observó en E27. |
| E28/E32/E33 | CIMD con servidor de prueba y configuración temporal. E32 añade módulos en una base auxiliar y usa vectores o datos sintéticos, según canal. E33 es una demo efímera con los módulos que ofrece. |

Los 1.634 nombres de addons son únicos e iguales entre catálogo e índice.
El registro efectivo contiene 686 modelos y 462 reglas HTTP. El índice
registra ocho errores de análisis. El material distingue existencia de una
declaración, carga en el registro, configuración y ejecución. El alcance
de esas categorías no equivale a verificar dinámicamente todos los addons.

## T015 y alojamiento

| Modalidad | Acreditado | Condición de ampliación |
|---|---|---|
| Docker local | Rutas y permisos sintéticos, worker, MCP autenticado y revocación, además de E27/E31. | Mantener versión, addons y fixtures fijados. Los canales y roles no ensayados permanecen como tales. |
| Odoo.sh | SSH y lectura ORM, PostgreSQL 16.16, módulos presentes y saldo cero del build de referencia. | En el build que se pretenda soportar, verificar catálogo, lectura MCP, denegación/revocación y turno o efecto controlado con los módulos y credenciales autorizados. Documentar neutralización y disponibilidad IAP/cron. |
| Odoo Online | Demo 20.0+e, sesión administrativa, consulta de agentes, discovery HTTP 200 y MCP 401 sin credencial. | Base privada de pruebas con versión/plan fijados, usuario interno de mínimo privilegio y roles adicionales cuando el canal lo permita. Probar lectura MCP autenticada, rechazo y revocación, reglas por compañía, canal, escritura sintética y readback por UI o interfaz autorizada. Registrar bloqueos de plan y acceso. Odoo Online excluye módulos personalizados. |

La demo pública no concede evidencia sobre configuración de una base
privada. La [documentación de Odoo Online](https://www.odoo.com/documentation/20.0/administration/odoo_online.html)
y de [bases neutralizadas](https://www.odoo.com/documentation/20.0/administration/neutralized_database.html)
delimita escenarios que pueden variar con el entorno. En S11, el dueño de
T015 registra actividad, negativa y condición de cierre para cada
alojamiento. El resultado insuficiente de una modalidad no bloquea la
investigación de la otra.

## Seguridad y redistribución

- **Datos y credenciales.** Sobre los 118 archivos del árbol, incluidos
  dos gzip, no se detectaron los patrones comprobados de claves comunes,
  credenciales en URLs, enlaces de acceso temporal o dominios privados de
  Odoo.sh. Los IDs y marcas que aparecen en las trazas de IAP están
  descritos como sintéticos. Este control no inspecciona el historial
  privado del operador ni certifica que no existan datos sensibles bajo
  otros formatos. No se encontraron dumps ni archivos de distribución
  de código Odoo en ese árbol.
- **Material derivado.** `structure.jsonl.gz` contiene declaraciones,
  firmas, decoradores, nombres, 66 esquemas de entrada y metadatos de XML/JS.
  `addons.jsonl` conserva entradas de manifiesto. El registro efectivo,
  el mapa de clientes y los grafos retienen relaciones y contratos.
  Excluir descripciones y expresiones disminuye el material copiado, pero
  no resuelve por sí solo si la extracción es redistribuible. La licencia
  publicada distingue el desarrollo de módulos compatibles de la
  redistribución de copias del software. Aplicar los términos de la
  suscripción o acuerdo vigente a cada artefacto con el titular o
  asesoría. [Licencias de Odoo](https://www.odoo.com/documentation/20.0/legal/licenses/licenses.html) ·
  [Acuerdo Enterprise](https://www.odoo.com/documentation/20.0/legal/terms/enterprise.html).
- **Control de publicación.** Inventariar ruta, procedencia, versión,
  contenido, titular, licencia/autorización, hash y decisión escrita.
  Priorizar documentación propia, observaciones sintéticas y resultados
  agregados con alcance claro. Si un derivado carece de autorización,
  conservar el original bajo acceso autorizado y producir una vista
  pública permitida. Las recetas y comprobaciones de CI se describen en
  [la propuesta](ci-proposal.md).

## Condiciones para el cierre

Continuar con la revisión de publicación y de evidencia por capacidad,
la recuperación de las cuatro subfases y el alcance pendiente de T015.
La síntesis S12 debe asignar **GO**, **CONDITIONAL GO** o **NO-GO** por
capacidad y modalidad, usando las pruebas requeridas por cada afirmación.
El cierre requiere trazabilidad con las historias fundacionales, cobertura
de los controles críticos, resultados del benchmark o su limitación
explícita, y aprobación humana conforme a la constitución. Los resultados
ya comprobados se conservan y se aceptan como insumos.
