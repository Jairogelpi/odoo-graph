# Implementation Plan: INV-00 · Investigación de agentes nativos

**Rama** `codex/001-mapa-agentes-odoo` · **Fecha** 2026-12-10<br>
**Especificación** [INV-00](spec.md)

## Summary

Cartografiar la compilación Enterprise local con documentación oficial,
lectura de su código, comprobaciones actuales de solo lectura y reutilización
de ensayos previos. La entrega es un mapa de rutas y límites con evidencia.

## Technical Context

- **Entorno observado.** Odoo Enterprise `20.0+e-20261202` en Docker local.
  Base preexistente de laboratorio `inv00_lab`, PostgreSQL 17.12.
- **Unidades de análisis.** Entradas, modelos, dependencias, herramientas,
  persistencia, identidad, confirmaciones, salidas y efectos.
- **Evidencia.** Metadatos de módulos y modelos, huellas del núcleo, documentación
  20.0 y resultados históricos con su configuración y sus límites.
- **Criterio de aceptación.** Una ruta se clasifica como ejercitada cuando existe un
  ensayo identificable sobre Odoo real. El método que aísla el proveedor se registra
  por separado. Metadatos y código confirman presencia y estructura. Una inferencia
  real, una combinación de alojamiento o una cobertura integral precisan evidencia propia.
- **Criterio de rechazo.** Toda generalización que exceda compilación, escenarios,
  permisos o módulos comprobados se registra como pendiente o refutada por la evidencia.

## Constitution Check

Revisión de la persona responsable de la investigación sobre la constitución
[1.0.0](../../.specify/memory/constitution.md), para la revisión de los
artefactos del 2026-12-10.

| Principio | Control previo | Resultado de la revisión documental |
|---|---|---|
| I | Separar fuentes, hipótesis y ensayos. | Conforme. [Método y antecedentes](research.md#evidencia-y-decisiones). |
| II | Priorizar Odoo y acotar versión y alojamiento. | Conforme. [Mapa y cobertura](research.md). |
| III | Identificar procedencia, identidad y evidencia. | Conforme para el inventario. [Modelo del mapa](data-model.md). |
| IV | Usar lectura e introspección reproducibles. | Conforme. [Comprobaciones](quickstart.md). |
| V | Evitar llamadas para levantar el mapa. | Conforme para esta fase. La comparación económica previa queda acotada en [investigación](research.md#evidencia-y-decisiones). |
| VI | Distinguir confirmación y ejecución automática. | Conforme para el mapa. Véanse PI-05, PI-07 y PI-09. |
| VII | Acceso de solo lectura y sin secretos. | Conforme para la investigación. Véanse PI-08, PI-12 y PI-20. |
| VIII | Separar intención, acción y efecto. | Conforme para la investigación. Véanse PI-06, PI-17 y PI-20. |
| IX | Registrar versiones y límites de restauración. | Conforme para la evidencia. La recuperación de producto queda fuera del alcance. |
| X | Permitir que el lector recorra las rutas. | Conforme para el documento. Validación de interfaz de producto no aplicable. |
| XI | Distinguir interfaces documentadas e internas. | Conforme. [Mapa](research.md#mapa-de-puntos-de-integración). |
| XII | Comprobar el entorno real y registrar resultados. | Conforme para presencia y estructura. [Comprobaciones](quickstart.md). |
| XIII | Documentar el valor y conservar resultados negativos. | Conforme para la investigación. [Antecedentes](research.md#evidencia-y-decisiones). |
| XIV | Trazar especificación, plan, tareas y pruebas. | Conforme. [Tareas de investigación](tasks.md). |

Las limitaciones de compatibilidad y las pruebas pendientes permanecen abiertas
en el mapa. El alcance actual no exige excepciones constitucionales.

## Project Structure

- [spec.md](spec.md) fija las preguntas y los criterios de aceptación.
- [research.md](research.md) contiene el mapa y las conclusiones de evidencia.
- [data-model.md](data-model.md) define las relaciones que documenta el mapa.
- [quickstart.md](quickstart.md) reproduce las comprobaciones actuales.
- [tasks.md](tasks.md) registra la trazabilidad y los pendientes.
- [inventory/README.md](inventory/README.md) caracteriza el entorno de referencia
  y describe el catálogo y el índice estático de todos sus addons.
- [dynamic/README.md](dynamic/README.md) documenta INV-00.04, el grafo
  de ejecución y las trazas de chat, automatización y herramientas.
- [semantic/README.md](semantic/README.md) describe INV-00.03, el grafo
  generado y sus consultas reproducibles.
- [context/README.md](context/README.md) documenta INV-00.05, el contexto
  enviado al modelo, la recuperación, el consumo observable y las métricas.
- [effects/README.md](effects/README.md) documenta INV-00.06, las 41
  herramientas configuradas, las capacidades fuente no activas y sus efectos
  directos, indirectos, externos, transaccionales y observados.
- [security/README.md](security/README.md) y [security/matrix.json](security/matrix.json)
  documentan INV-00.07 por principal, control, ruta y superficie de riesgo,
  con separación entre hechos estáticos, pruebas nativas y cobertura pendiente.
- [integration/README.md](integration/README.md) y [integration/catalog.json](integration/catalog.json)
  documentan INV-00.08 por capacidad, contrato, alojamiento y evidencia.

INV-00.02 e INV-00.03 se verificaron en la compilación y base de referencia
indicadas. E17 completa el inventario de los contextos web capturados, los
contratos de salida de las herramientas configuradas y la consulta de
permisos efectivos.

INV-00.06 reconcilia configuración, productores fuente y trazas existentes.
La atribución dinámica de las herramientas no ejercitadas y los efectos que
dependen de modelos/configuraciones arbitrarios permanecen delimitados en
[el catálogo de efectos](effects/README.md).

INV-00.07 caracteriza los controles de seguridad verificados en Docker y por
SSH/ORM en Odoo.sh. Odoo Online, acciones personalizadas, pruebas de abuso y
la política de los proveedores quedan identificados como límites, no como
afirmaciones de seguridad.

## Complexity Tracking

Alcance documental. Los puntos internos se registran para evaluar
compatibilidad si una especificación futura necesita utilizarlos.
