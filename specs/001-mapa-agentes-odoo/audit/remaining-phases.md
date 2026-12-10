# Especificación de continuación · INV-00.09 a INV-00.12

**Base** `337e38d597d93b6436937ae02c7b0562ced09d8e`.
**Estado** Alcance propuesto, pendiente de ejecutar. Mantener la constitución
1.0.0, las trazas positivas y negativas y la numeración de INV-00.01 a
INV-00.08. Esta especificación añade criterios para investigar capacidades.
La aprobación para implementar el producto se decidirá después de INV-00.12.

## INV-00.09 · Estado, persistencia y versionado

**Pregunta.** ¿Qué estado existe, quién lo puede alterar y qué se puede
comparar, restaurar o compensar con garantías verificables?

- **S09.1** Cartografiar configuración del agente, skill, herramienta,
  fuente, compositor, permisos y automatización. Separar configuración,
  código/artefactos, estado de sesión, trabajo diferido y estado empresarial.
  Registrar modelos, claves, XML ID, dependencia, ciclo de vida, archivo,
  visibilidad y relación con commits, transacciones y entrega externa.
- **S09.2** Reutilizar la evidencia de E15/E19/E23/E31 para persistencia y
  los estudios locales L2, VC-01 y VC-02 para versionado. Por cada antecedente,
  identificar versión, módulo experimental, escenario, oráculo y diferencias
  con el núcleo auditado. La prueba de una extensión acredita esa extensión
  y esa versión.
- **S09.3** Verificar en una base sintética los casos faltantes de exportar,
  comparar y restaurar configuraciones entre versiones compatibles, edición
  concurrente, cambio externo, instalación/actualización/desinstalación,
  dependencias desaparecidas y permisos revocados. Incluir fallo a mitad de
  operación, dos transacciones, reintento e idempotencia. Confirmar estado
  después del commit con consulta independiente. Registrar cuándo procede
  compensación de negocio y cuándo la acción externa es irreversible.
- **Aceptación.** Matriz por objeto y operación que indica reversibilidad,
  ámbito, responsable, condiciones de error, pre/post comprobados y piezas
  inaccesibles. El control de conflicto no sobrescribe cambios externos en
  los casos aceptados. La restauración de configuración no se usa como
  prueba de reversión empresarial. Un caso previo equivalente y trazable se
  acepta sin repetirlo.

## INV-00.10 · Arquitectura e integración visual

**Pregunta.** ¿Qué recorrido puede presentar una futura interfaz para que
una persona entienda quién hizo qué, con qué permiso y qué cambió?

- **S10.1** Continuar E17 y PI-24. Inventariar por flujo el cliente web,
  comandos, menús, acciones, servicios, registros Owl, compositores,
  canales, bus y controles de servidor asociados. Registrar contrato
  público o privado, addon y versión, modalidad, punto de entrada, salida,
  accesibilidad y errores.
- **S10.2** Reconstruir recorridos de inventario, chat, detalle de
  ejecución, aprobación o rechazo, cambio de permiso, fallo parcial y
  consulta de evidencia. Incluir roles interno, administrador, portal e
  invitado cuando existan. Distinguir acceso al estado de capacidad de
  intervenir. Trazar cada UI a ejecución y efecto o a un estado desconocido.
- **S10.3** Preparar prototipos documentales con los escenarios y criterios
  de comprensión. Verificar en el cliente nativo acuerdos de servicio y
  compatibilidad que queden abiertos. Evaluar si perfiles de prueba
  distinguen intención, efecto, riesgo, permiso y fuente sin depender de
  detalles internos. Probar teclado, estados vacío/error y visibilidad por rol.
- **Aceptación.** Catálogo de superficies, mapa de recorridos, matriz de
  extensibilidad y permisos por modalidad, evidencia por escenario y
  resultados de evaluación con criterios previos. Tener un componente
  registrado no acredita un recorrido usable ni autorización de servidor.

## INV-00.11 · Validación experimental integral

**Pregunta.** ¿Qué afirmaciones críticas sobreviven a una validación con
oráculos independientes, casos límite y dimensiones comparables?

- **S11.1** Congelar la lista de afirmaciones, riesgos y evidencia requerida.
  Prerregistrar cobertura mínima por entrada, efecto y control, identidad,
  versión y alojamiento. Identificar cuándo un fixture es indispensable y
  cuándo la reivindicación exige proveedor real. Reutilizar los casos
  completados con mismo mecanismo, oráculo y condiciones. Añadir solo las
  celdas que puedan cambiar una decisión o estén exigidas por el alcance.
- **S11.2** Cerrar T015 por modalidad. Hacer pruebas permitidas en un
  entorno privado Odoo Online y en el build Odoo.sh que se pretenda soportar.
  Comparar pre/post, acceso permitido y denegado, revocación y catálogo.
  Registrar prohibiciones de plan o neutralización como restricción de ese
  entorno. No inferir paridad. Documentar la prueba pendiente con dueño y
  dependencia si el acceso sigue ausente.
- **S11.3** Prerregistrar y ejecutar por separado el [benchmark A/B/C](benchmark.md).
  Validar reproducibilidad, procedencia y seguridad con los [controles de
  CI](ci-proposal.md), y conservar medidas y resultados negativos.
- **Aceptación.** Matriz escenario → hipótesis → oráculo → resultado →
  artefacto con versión. Toda afirmación crítica obtiene una prueba o queda
  limitada y fuera de la decisión que dependía de ella. El benchmark
  informa incertidumbre, recursos, errores y alcance por familia.

## INV-00.12 · Síntesis y viabilidad definitiva

**Pregunta.** ¿Qué se puede construir con evidencia suficiente, qué
depende de condiciones que aún deben cumplirse y qué se debe descartar?

- **S12.1** Preparar una ficha por capacidad y modalidad con integración
  candidata, alcance, evidencia individual, alternativas nativas,
  dependencias, riesgo, reversibilidad, esfuerzo, coste e incertidumbre.
  Vincular cada decisión con PI, requisitos fundacionales y pruebas.
- **S12.2** Resolver cada ficha con **GO**, **CONDITIONAL GO** o **NO-GO**.
  GO requiere pruebas pertinentes y controles comprobados en el alcance
  que se pretende soportar. CONDITIONAL GO exige condición, dueño y
  criterio de reevaluación. NO-GO conserva el contraejemplo, bloqueo o
  coste que justifica no avanzar. Una afirmación únicamente documental
  nunca habilita una capacidad crítica.
- **S12.3** Revisar requisitos US-01 a US-12 y los principios I–XIV, sellar
  hashes y antecedentes y registrar la aprobación humana. Toda excepción
  debe identificar alcance y condición de expiración. Las incertidumbres
  que bloquean capacidades críticas se resuelven antes de aprobarlas.
- **Aceptación.** Informe de decisión y matriz de viabilidad que distinguen
  probado, histórico, declarado, documental, inferido y desconocido.
  Cualquier cierre parcial indica exactamente qué capacidades y
  modalidades autoriza. Las tareas restantes tienen dueño y condición
  verificable de cierre.

## Orden y responsabilidades

| Bloque | Responsable propuesto | Dependencia y salida |
|---|---|---|
| S09 | Investigador de persistencia | Congelar casos E15/E19/E23/E31 e importar únicamente metadatos de antecedentes autorizados. |
| S10 | Investigador de interfaz y seguridad | Usar E17 y controles de identidad. Comparar alcances nativos y por extensión. |
| S11 y T015 | Responsable de experimentos y administrador de cada entorno | Trazabilidad y permisos de las bases de prueba, casos priorizados de S09/S10, reserva y presupuesto aprobados. |
| S12 | Arquitecto y responsable de proyecto | Resultados de S09–S11, revisión de seguridad/redistribución y aprobación humana. |

El trabajo documental de S09 y S10 puede avanzar en paralelo. T015 requiere
acceso a entornos autorizados, pero no bloquea la caracterización local
ni el prerregistro del benchmark. No se asigna un GO global mientras
persistan diferencias de evidencia entre capacidades y modalidades.
