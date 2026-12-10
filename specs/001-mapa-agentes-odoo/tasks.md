# Tasks: INV-00 · Investigación de agentes nativos

## Phase 1 · Preparación

- [x] T001 Registrar la aprobación humana de la constitución 1.0.0 en [constitution.md](../../.specify/memory/constitution.md).
- [x] T002 Crear la rama y verificar FR-001 a FR-005 con la [especificación](spec.md), el [plan](plan.md) y el [checklist](checklists/requirements.md).

## Phase 2 · Identificación de la evidencia

- [x] T003 [P] Indexar antecedentes, ensayos, resultados negativos y decisiones con su alcance (FR-003, FR-004, E4 a E8 en [research.md](research.md)).
- [x] T004 [P] Confirmar versión, inventario de metadatos y huellas del núcleo de forma reproducible (FR-005, E1 a E3 en [quickstart.md](quickstart.md)).

## Phase 3 · US1 · Recorrido del agente

**Comprobación independiente.** Cada familia tiene una entrada, una secuencia
de componentes y un límite.

- [x] T005 [US1] Trazar las seis familias de entrada y sus bifurcaciones hasta la salida (FR-001, FR-002, SC-001 en [research.md](research.md#recorridos)).
- [x] T006 [US1] Registrar límites de observabilidad, ausencia de sesión, confirmación y efectos indirectos (FR-002, FR-003, PI-05 a PI-12 y PI-20 en [research.md](research.md)).

## Phase 4 · US2 · Puntos de integración

**Comprobación independiente.** Cada punto tiene identificación, categoría,
alcance y una fuente consultable.

- [x] T007 [US2] Contrastar superficies documentadas con el árbol nativo y los ensayos previos (FR-003, SC-002 en [research.md](research.md#mapa-de-puntos-de-integración)).
- [x] T008 [US2] Registrar modalidades de alojamiento, comprobación actual de descubrimiento y criterios de cierre (FR-004, SC-003 en [research.md](research.md#compatibilidad-y-cuestiones-abiertas)).

## Phase 5 · Revisión y seguimiento

- [x] T009 Verificar enlaces, cobertura de los 14 principios y trazabilidad (FR-005, SC-004 en [plan.md](plan.md#constitution-check)).
- [x] T010 [US1] Verificar inferencia IAP real. E27 verifica embeddings, recuperación y lectura. E31 completa la sesión persistida con vista previa, confirmación única y escritura verificada por SQL ([traza E31](dynamic/iap-confirmed-turn.json)).
- [x] T011 [P] [US2] Explicar los puertos anunciados y ejecutar una lectura MCP autenticada con un cliente HTTP y URL explícita (FR-003, FR-004, E9 y E10 en [research.md](research.md#evidencia-y-decisiones)).
- [x] T012 [P] [US2] Verificar U4 para cambios parciales, diferidos y externos locales, y documentar el alcance de atribución antes de diseñar controles (FR-003, E23 en [auditoría de atribución](compatibility/README.md#u4--atribución-empresarial)).
- [x] T013 [P] [US2] Verificar OAuth por descubrimiento, consentimiento, PKCE, lectura y revocación con un cliente prerregistrado de laboratorio (FR-003 y FR-004, E11 en [research.md](research.md#evidencia-y-decisiones)).
- [x] T014 [P] [US2] Verificar los casos locales seleccionados de subagentes, Live Chat, automatizaciones y revocación (FR-002 y FR-003, E13 en [research.md](research.md#evidencia-y-decisiones)).
- [ ] T015 [P] [US2] Verificar la configuración efectiva, MCP autenticado, permisos y efectos en una base privada de pruebas de Odoo Online y los canales no ejercitados del build Odoo.sh. E26 verifica SSH/ORM en Odoo.sh, E32 verifica los casos locales de Helpdesk, Social, subagentes e invitados, y E33 verifica la demo oficial Online ([resultados](compatibility/follow-up.json)).
- [x] T016 [US3] Caracterizar el contenedor y reconciliar los estados de la base con todas las rutas de addons efectivas (FR-006, SC-005, E14 en [inventory/README.md](inventory/README.md)).
- [x] T017 [US3] Generar y verificar el índice estructural de todos los addons con código, con huellas y errores de extracción (FR-006, SC-005, E14 en [inventory/README.md](inventory/README.md)).
- [x] T018 [US1] Trazar un turno nativo con aprobación y otro con permiso revocado, correlacionar el efecto en PostgreSQL y repetir las pruebas HTTP nativas (FR-007, SC-006, E15 en [dynamic/README.md](dynamic/README.md)).
- [x] T019 [US3] Ampliar el índice de INV-00.02 con destinos relacionales, contratos declarados y registro efectivo de modelos y rutas (FR-006, SC-005, E16 en [inventory/README.md](inventory/README.md)).
- [x] T020 [US2] Generar y comprobar el grafo de INV-00.03 con consultas por agente, herramienta y ejecución (FR-008, SC-007, E16 en [semantic/README.md](semantic/README.md)). Mantener T018 como evidencia dinámica.
- [x] T021 [US3] Capturar registros web efectivos y describir las salidas de rutas de agentes y herramientas configuradas (FR-006, SC-005, E17 en [inventory/README.md](inventory/README.md)).
- [x] T022 [US2] Añadir la consulta ORM de permiso efectivo y comprobar el cambio de resultado tras retirar un grupo del usuario (FR-008, SC-007, E17 en [semantic/README.md](semantic/README.md)).
- [x] T023 [US1] Verificar los disparos por cambio de registro y trabajo programado, el efecto de la herramienta y el rechazo al retirar la compañía (FR-009, SC-008, E18 en [dynamic/README.md](dynamic/README.md)).
- [x] T024 [US1] Generar y comprobar los recorridos del grafo de INV-00.04 contra las trazas de origen (FR-009, SC-008, E18 en [dynamic/README.md](dynamic/README.md)).
- [x] T025 [US1] Reproducir e incorporar la acción IA síncrona y el campo IA (FR-009, SC-008, E19 en [dynamic/README.md](dynamic/README.md)).
- [x] T026 [US1] Ejecutar una regla programada con un worker real y verificar el efecto desde otra conexión (FR-009, SC-008, E19 en [dynamic/README.md](dynamic/README.md)).

## Phase 6 · INV-00.05 · Contexto e inteligencia

- [x] T027 [US4] Mapear las capas de información, su recuperación y sus fronteras de envío y persistencia (FR-010, SC-009).
- [x] T028 [US4] Verificar en solo lectura el índice y el estado del corpus, reconciliar las rondas de las trazas y documentar el límite de medición y las oportunidades de optimización (E20 en [mapa del contexto](context/README.md)).
- [x] T029 [US4] Auditar llamadas auxiliares y fuentes de contexto inicial. Comprobar filtros y límites de la recuperación nativa con vectores sintéticos en una tabla temporal (E21 en [mapa del contexto](context/README.md)).
- [x] T030 [US4] Medir la recuperación nativa con embeddings reales generados localmente, incluyendo preguntas sin evidencia (E22 en [datos del ensayo](context/retrieval-e5.md)).
- [x] T031 [US4] Verificar embeddings, recuperación, elección remota y saldo agregado. E27 recuperó la fuente sintética y eligió ai_tool_get_fields. E31 eligió ai_tool_update_records y verificó el cambio confirmado. Saldo inicial 10.0, última lectura 9.8626. Sin telemetría por llamada ([preflight](dynamic/iap-preflight.json)).
- [x] T032 [US2] Verificar DCR y CIMD hasta la lectura MCP y revocación del token en Docker, con documento CIMD sintético (E23 en [auditoría MCP](compatibility/README.md#u2--mcp-con-dcr-y-cimd)).
- [x] T033 [US2] Verificar revocación HTTP de grupo, ampliar casos locales por canal y delimitar la matriz de alojamiento (E23 en [auditoría de canales](compatibility/README.md#u3--identidad-canales-y-alojamiento)).
- [x] T034 [US2] Comprobar CIMD con un cliente de prueba externo cuyo documento se sirvió realmente por HTTPS. Descubrimiento, fetch, PKCE, consentimiento, token, lectura MCP y revocación pasaron; la interoperabilidad con un cliente público de producción queda fuera de esta prueba (E28 en [auditoría MCP](compatibility/README.md#u2--mcp-con-dcr-y-cimd)).

## Phase 7 · INV-00.06 · Herramientas y efectos

- [x] T035 [US5] Reconciliar cada herramienta configurada con su productor, XML ID, flags AI/MCP y salida; separar helpers, herencia y código no activo (FR-011, SC-010, E24 en [catálogo](effects/README.md)).
- [x] T036 [US5] Clasificar escrituras, lecturas/divulgación, cambios de sesión/contexto, acciones de interfaz y llamadas externas; anotar identidad, acceso, compañía y confirmación por ruta (FR-011, E24).
- [x] T037 [US5] Registrar efectos indirectos, diferidos, transaccionales y riesgos de repetición/egress; separar los efectos configurables por modelo de los demostrados (FR-011, E24).
- [x] T038 [US5] Cruzar el catálogo con las trazas de escritura aprobada/revocada, worker, MCP autenticado y webhook commit/rollback (SC-010, E15, E19, E10-E11 y E23).
- [x] T039 [US4] Verificar por SSH y ORM el saldo IAP de Odoo.sh en el build de referencia: cero. La inferencia autorizada se ejecutó en inv00_lab. E31 terminó con 9.8626 créditos y una escritura comprobada. No se compraron créditos (E26, E27, E31).
- [x] T040 [US5] Actualizar especificación, modelo documental, plan, checklist, mapa de evidencia y registro de incertidumbres para INV-00.06 (FR-011, SC-010, E24-E25).

## Phase 8 · INV-00.07 · Seguridad

- [x] T041 [US6] Reconciliar identidades, permisos de modelo/registro, grupos de acciones y controles de sesión con ACL, código y pruebas nativas (FR-012, SC-011, E29 en [matriz de seguridad](security/README.md)).
- [x] T042 [US6] Relacionar chat, portal, automatización, subagente, invitado y MCP con usuario, compañía y revalidación a la ejecución (E13, E18, E23, E29).
- [x] T043 [US6] Registrar límites de confirmación, sudo, DCR/CIMD, fuentes y egress como superficies de riesgo separando controles demostrados de hipótesis (E24, E28-E29).
- [x] T044 [US6] Añadir la matriz JSON, el informe, la trazabilidad y los límites de cobertura de INV-00.07 sin modificar addons (FR-012, SC-011).

## Phase 9 · INV-00.08 · Integración

- [x] T045 [US2] Reconciliar PI-01 a PI-22 con el mapa y añadir JSON-2 y extensiones web como PI-23 y PI-24 (FR-013, SC-012, E34).
- [x] T046 [US2] Publicar la capacidad de observación, extensión, modificación, interceptación y bloqueo por punto, con evidencia y frontera donde corresponda ([catálogo](integration/catalog.json)).
- [x] T047 [US2] Contrastar el catálogo con las pruebas de IAP, Docker, Odoo.sh y demo Online y declarar las comprobaciones que aún requieren una base privada (E26, E31, E32, E33).

## Dependencies & Execution Order

T001 y T002 preceden a T003 y T004, que pueden hacerse en paralelo.
T005 y T006 aportan los recorridos que usa T007. T009 revisa el resultado
de T007 y T008. T010 a T015 son seguimientos de investigación con condiciones
de cierre propias. T016 establece la población que utiliza T017.
T027 y T028 reutilizan el inventario y las trazas de INV-00.04.
T035 a T038 reutilizan configuration.json, tool-outputs.json y las trazas
cerradas de INV-00.04. T041 a T044 reutilizan las trazas de identidad,
revocación, compañía, MCP, canales y efectos; E29 separa la inspección estática
de los casos que sí se ejecutaron.
