# Concordancia con el alcance fundacional

Base auditada `337e38d597d93b6436937ae02c7b0562ced09d8e`. Fuente fundacional
«INV-00 — Descubrimiento y caracterización de la arquitectura nativa de
agentes de Odoo 20», adjunto histórico `dbdf1e4b-b807-4706-b92b-6dce12702ba1`,
SHA-256 `7c625d798043a2a498ac0f3bd2c66c66af2061e4844ca886956e45e3c12f3d6e`.
Contiene contexto, pregunta, objetivo, usuarios y US-01 a US-12. El
encargo de auditoría restituye explícitamente los nombres de INV-00.09 a
INV-00.12. La siguiente concordancia compara criterios y no equipara
historias que comparten numeración.

| Historia fundacional | Correspondencia en la especificación vigente | Reducción, ausencia o seguimiento |
|---|---|---|
| US-01 · Inventario | US3, FR-001/006, SC-005. Inventario de 1.634 addons y registro local. | Cubierto en la compilación capturada. Identificar con más precisión los módulos de laboratorio y las dependencias externas inaccesibles. |
| US-02 · Grafos | US2/US3, FR-008/009, SC-007/008. Grafos consultables y evidencias tipadas. | Falta una identidad fuerte por relación, alcance por entorno y representación sistemática de lo desconocido. El semántico conserva tres ejecuciones, frente a doce recorridos en el dinámico. |
| US-03 · Ejecuciones | US1, FR-002/007/009, SC-001/006/008. | Buen resultado para rutas seleccionadas. Errores, reintentos, ejecuciones parciales y segmentos inaccesibles aparecen en trazas dispersas. No hay matriz experimental común por canal, transporte y modalidad. |
| US-04 · Puntos de integración | US2, FR-003/013 y SC-002/012. | El catálogo tiene 24 puntos. La evidencia agrupada por punto no acredita todas sus dimensiones ni la portabilidad de métodos privados. |
| US-05 · Contexto y coste | US4, FR-010, SC-009. | Recuperación y oportunidades identificadas. No hay línea base comparable de latencia, cobertura de información necesaria y redundante, consumo por petición ni ahorro reproducido del grafo. |
| US-06 · Seguridad | US6, FR-012 y SC-011. | Caracterización representativa de grupos, compañía, invitado y OAuth. Quedan permisos y operaciones privilegiadas por entorno y modalidad. |
| US-07 · Efectos y transacciones | US5, FR-011, SC-010 y E23/E24/E31. | Se conserva evidencia de efectos directos, indirectos, parciales y externos. Falta un oráculo general por ruta y una clasificación consistente de reintento, durabilidad y compensación. |
| US-08 · Personalización y versionado | Sin historia ni criterio dedicado. Hay menciones de configuración, efectos y evidencia previa. | Reponer configuración frente a código y estado empresarial, diferencias, dependencias, concurrencia, reversión y recuperación. INV-00.09. |
| US-09 · Integración visual | E17 y PI-24. | Se redujo a inventario de componentes y registros. Faltan rutas de interacción, extensibilidad, permisos, compatibilidad y legibilidad aplicada a decisiones. INV-00.10. |
| US-10 · Alojamiento | FR-004, SC-003 y T015/U3. | Docker tiene evidencia funcional. Odoo.sh aporta lectura SSH/ORM y Online aporta descubrimiento y lecturas de demo. Falta una matriz independiente con pruebas de efectos y permisos por modalidad y plan. |
| US-11 · Reutilización | FR-003/008/013, SC-007/012. | Se puede consultar parte del material por entidad. Faltan referencias direccionables, detección de obsolescencia y evaluación de utilidad y recuperación selectiva con tareas reservadas. |
| US-12 · Viabilidad | U1–U4 y ADR históricos citados en E7/E8. | Falta decisión por capacidad con dependencias, incertidumbres, límites y criterios GO, CONDITIONAL GO o NO-GO. INV-00.12. |

## Constitución 1.0.0

| Principio | Dictamen sobre el commit | Criterio que falta acreditar |
|---|---|---|
| I. Investigación antes de implementación | Parcial. Buen registro de versiones, ensayos y negativos. | Prerregistro y reproducción integral con artefactos congelados y referencia a la evidencia primaria. |
| II. Odoo nativo | Parcial. El núcleo observado coincide con las huellas citadas y hay ensayos nativos. | Compatibilidad contractual por integración, versión y alojamiento. Separar addon experimental de comportamiento nativo. |
| III. Conocimiento estructurado | Parcial. Identidad de nodos, procedencia y relaciones consultables. | Identidad por relación, actualización incremental, invalidación y estado de evidencia por capacidad. |
| IV. Determinismo | Parcial. Inventario y oráculos SQL reutilizables. | Identificar qué decisiones se resuelven sin modelo y medirlos con las mismas tareas. |
| V. Eficiencia de IA | Parcial. Embeddings y saldo agregado acotados. | Medición comparable por tarea, tokens y coste conforme al contrato de cada proveedor. |
| VI. Control humano | Parcial. Confirmación E31 y revocación E23 verificadas. | Distinguir cobertura por canal y automatización. Validar rechazo y vistas previas en los puntos que se quieran habilitar. |
| VII. Seguridad | Parcial. Matriz de identidades y controles. | Revisar redistribución, alcance por modalidad y casos faltantes. No elevar el inventario de ACL a certificación de toda configuración. |
| VIII. Observabilidad y trazabilidad | Parcial. Trazas y contraejemplos útiles. | Atlas persistido de relaciones y oráculos de efectos, incluidos reintentos y compensaciones. |
| IX. Versionado y recuperación | Pendiente. Antecedentes externos de VC y alcance de restauración aún sin reconciliar con la base. | Clasificar y comprobar versionado, conflictos y restauración en INV-00.09. |
| X. Experiencia de usuario | Pendiente para investigación visual. | Reconstruir recorridos y evaluar qué puede comunicar una futura capa visual sin pérdida de permisos o procedencia. |
| XI. Interoperabilidad | Parcial. MCP verificado en Docker y APIs documentadas. | Matriz por contrato, permisos, extensiones y modalidad. |
| XII. Calidad de ingeniería | Parcial. JSON regenerable y pruebas puntuales. | CI reproducible, referencias verificadas, plataforma fijada y revisión independiente antes del cierre. |
| XIII. Diferenciación y valor | Pendiente. Hay evidencia de estudios anteriores con tareas y brazos distintos. | Benchmark A/B/C, criterios previos y límites de coste, corrección y cobertura. |
| XIV. Especificaciones | Parcial. Los artefactos enlazan requisitos existentes. | Restituir historias y condiciones omitidas, registrar desviaciones y someter el cierre a revisión humana. |

El `Constitution Check` original es una revisión acotada al mapa. Las
calificaciones «conforme para el mapa» no constituyen una aprobación de
cierre de una exigencia fundacional reducida o diferida. El criterio de
gobernanza aplicable consta en la [constitución](../../../.specify/memory/constitution.md).
