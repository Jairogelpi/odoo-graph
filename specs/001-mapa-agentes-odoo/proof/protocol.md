# INV-00.11.04 · Representación y verificación de cadenas de evidencia

## Alcance e hipótesis

La referencia experimental es `0cc3b4414f404a55e0bd56df3b6fc391da6d8328`.
Se conservan los resultados positivos y negativos, la rúbrica y los
registros históricos. La constitución 1.0.0 rige el aislamiento de
fuentes, el control humano, la trazabilidad y la evaluación reproducible.
El estudio examina una afirmación empresarial con alcance, valor,
premisas, fuentes y estado de prueba. La reserva de Odoo permanece cerrada.

| Hipótesis | Contraste fijado |
|---|---|
| H1 | C presenta enlaces explícitos frente a A |
| H2 | D presenta premisas distintas frente a C |
| H3 | E presenta el control de suficiencia frente a D |
| H4 | Una auditoría separada de citas históricas identifica pruebas alternativas sin cambiar la rúbrica original |
| H5 | La ganancia del mejor contraste se mide con el mismo conjunto de fuentes y una guarda de tokens |

## Experimentos

1. **Diagnóstico histórico.** Conciliar las huellas de las 28 respuestas y
   los contextos exactos de INV-00.11.03. Para los 112 campos registrar
   corrección, candidatos, pasajes entregados, referencias emitidas,
   referencias válidas, cobertura de anclas exigidas, ausencia de cita,
   insuficiencia y evidencia competidora. Codificar la causa observable
   más temprana. Mantener como desconocida cualquier causa interna,
   incluida la diferencia entre razonamiento y presentación. Una cita
   acredita selección observable de una referencia, con independencia
   del uso causal del pasaje. Auditar aparte alternativas semánticas
   concretas y mantener el resultado estricto.
2. **Control S de suficiencia.** Tras congelar los contextos A–E,
   seleccionar fuentes con acceso explícito a los conjuntos del
   oráculo de desarrollo. Entregar los mismos hechos de origen en
   formato A, con información suficiente para resolver los casos
   decidibles y con la evidencia negativa o conflictiva disponible
   para los demás. Ocultar las etiquetas, los valores esperados y la
   pertenencia de las fuentes a una combinación válida. Reportar S
   aparte del contraste de producto.
3. **Presentación A–E.** A presenta registros independientes, B los
   agrupa por entidad, C muestra relaciones de procedencia entre
   roles del mismo sujeto, D ordena los roles de cada afirmación y
   lista un ID por premisa, E añade la inspección de suficiencia
   formal. El orden común de captura y el límite de cinco fuentes
   fijan el recuperador sintético. Se compara la misma proyección
   de los mismos registros sin ampliar el recorrido. Los roles del
   contrato, el alcance solicitado y los valores observados son
   iguales en A–E. Los encabezados representan esos datos de
   forma distinta.
4. **Pruebas difíciles.** Seis casos y dos afirmaciones por caso
   ejercitan pruebas alternativas, ausencia de una premisa recuperable,
   obsolescencia, conflicto vigente, diferencias de compañía y usuario,
   aceptación técnica, ejecución parcial y condiciones explícitas.
5. **Verificación.** Probar de forma determinista los IDs, integridad de
   su contenido, vigencia, versión, entidad, compañía, usuario,
   condiciones y cobertura de roles. Un terminal puede indicar
   valor verdadero o falso si sus premisas están cubiertas. Un terminal
   ausente o sin premisas suficientes produce abstención. Dos valores
   opuestos y vigentes del mismo alcance producen conflicto. Los
   registros ficticios proporcionan los átomos tipados del experimento.
   Su integridad y encaje se pueden verificar. La fiabilidad semántica
   de los registros reales requiere contrastarlos con la fuente y el
   entorno que produjo el evento.

## Comparabilidad y decisión

Fijar Haiku 4.5 del piloto, temperatura 0, una inferencia por tarea y brazo,
máximo de 512 tokens de salida y 1.400 tokens locales de entrada con
`o200k_base`. Incluye enunciado, registros e instrucciones de usuario.
Registrar también tokens de API, latencia, coste, contrato inválido,
errores del proveedor y tiempo de construir cada representación.
Equilibrar el orden de A–S con seis rotaciones. Conservar ensayos fallidos.

La unidad principal es la tarea. Medir valores, afirmaciones con todas
las citas, tareas completas, precisión de las citas, roles cubiertos,
abstenciones correctas, desacuerdos y verificaciones falsas. Registrar
en paralelo resultados estrictos y diagnóstico de alternativas.

Para recomendar una variante para otra investigación, exigir frente a A
al menos dos afirmaciones adicionales con respaldo completo de las doce,
cero incrementos de valores erróneos y de afirmaciones sin respaldo,
cero afirmaciones materiales erróneas sobre permisos y efectos, y un
máximo del 20 % de aumento de tokens reales de entrada. Informar el
conteo por tarea. S queda fuera de esta decisión. Conservar el grafo
tipado fijo como referencia competitiva. La muestra sirve para decidir
qué simplificar o validar y deja abierta la generalización a Odoo.
