# Propuesta de CI para integridad y trazabilidad

**Estado** Diseño de comprobaciones. Esta auditoría no instala un flujo de
GitHub Actions. Los resultados observados para el commit están en
[verification.json](verification.json).

## Controles de cada cambio

| Puerta | Comprobación automatizada | Falla cuando… |
|---|---|---|
| C1 · Formato y esquemas | Parseo estricto de JSON, JSONL y gzip con límites de tamaño y claves duplicadas prohibidas. Validar esquemas versionados de grafo, catálogo, evidencia, entorno y benchmark. | Falla el parseo, los tipos cambian sin versión o hay una clave duplicada. |
| C2 · Identidades y referencias | Validar IDs FR, SC, T, E, PI, caso, nodo y relación. Resolver archivo y selector. Usar JSON Pointer para objetos, clave declarada para colecciones, ancla Markdown comprobada y artefactos restringidos con hash y estatus explícito. | Hay un ID duplicado, un extremo huérfano, una referencia que no resuelve o una relación sin identidad, versión, procedencia y estado. |
| C3 · Capacidades | Exigir exactamente las cinco dimensiones por PI y evidencia individual para una afirmación positiva. Validar tipo, entorno, addons, modo de transporte, resultado, limitaciones y carácter primario o secundario. Resolver dimensiones desconocidas sin elevar su grado. | Se presenta una posibilidad, documentación o antecedente como verificación dinámica. Falta procedencia o se declara soporte donde solo hay una demo. |
| C4 · Integridad dinámica | Comprobar continuidad del camino, pertenencia y orden, transiciones admisibles, referencia cruzada de una llamada y efecto. Validar que la clase de resultado coincide con su oráculo y que escrituras persistentes aportan comprobación tras commit. | Se atribuye una escritura a un mensaje de éxito sin verificación, se pierde el negativo o se confunden simulación, rollback y efecto confirmado. |
| C5 · Regeneración aislada | Ejecutar ambos generadores en un árbol temporal con Python e insumos fijados. Comparar primero JSON semántico sin cambiar orden de listas. Normalizar sólo claves de objetos y serialización determinista. Registrar hash de artefacto publicado y hash canónico. | Hay deriva de contenido o el artefacto publicado no coincide con el formato canónico una vez adoptado. Comprobar que la ejecución no edita el checkout. |
| C6 · Cobertura y estado | Generar FR/SC → T → E → PI/escenario y decisión. Detectar disminuciones de alcance respecto al manifiesto fundacional. Los casos reemplazados se enlazan y la historia se conserva. | Un requisito se elimina sin decisión aprobada, desaparece un resultado negativo o se cierra una tarea sin la evidencia exigida por su criterio. |
| C7 · Publicación | Escanear blobs y archivos comprimidos incorporados, con detectores de secretos, datos de negocio, hosts privados y material derivado. Exigir manifiesto por ruta con fuente/versiones, clasificación, licencia/permiso, digest y responsable. | Aparece un secreto o el manifiesto deja un derivado en revisión. Cualquier excepción tiene que pertenecer al responsable autorizado y quedar fechada. |

Cada informe de CI debe indicar commit, versión del verificador, norma
usada, resultados de cada control y rutas afectadas. Los datos de una
coincidencia sensible se limitan a ruta, regla y recuento en logs públicos.
Para las 30 relaciones semánticas con la misma terna, una clave estable
puede incluir el origen declarado y el ámbito. Esto conserva relaciones
legítimas con distinta evidencia. Un informe de migración debe demostrar
que conservar multiplicidad no duplica hechos.

## Separación de ejecuciones

- **Pull request público.** Controles sin red externa, sin credenciales,
  permiso `contents: read`, herramienta y acciones fijadas por versión o
  SHA. Ejecutar el parser y los generadores únicamente en un runner
  aislado. No descargar Odoo Enterprise ni ejecutar los scripts de Shell
  de laboratorio en este flujo.
- **Runner privado autorizado.** Ejecutar solo al cambiar una versión,
  una afirmación crítica o un fixture. Fijar imagen, licencia, hashes del
  código y addons, esquema, identidad, compañía y datos de prueba. Emitir
  registro firmado de modalidad, proveedor real o fixture, pre/post y
  limpieza. Publicar únicamente resúmenes filtrados y autorizados.
- **Benchmark reservado.** Job separado bajo control de quien custodia la
  reserva, con presupuesto y manifiesto aprobado. El evaluador y las
  respuestas de referencia quedan fuera del entorno que consulta el agente.
- **Aprobación de publicación.** C1–C7 deben pasar, y un responsable
  revisa autorización, privacidad y desviaciones. CI puede detectar
  ausencia de una autorización; no determina por sí sola el derecho a
  redistribuir un artefacto.

## Reproducir la comprobación de los generadores

Extraer `git archive 337e38d597d93b6436937ae02c7b0562ced09d8e` a una carpeta
temporal. Guardar allí una copia y SHA-256 de los dos grafos del commit.
En la copia, ejecutar los comandos siguientes con Python 3.14.10 y
comparar los JSON parseados y los hashes previos y posteriores.

```text
python specs/001-mapa-agentes-odoo/semantic/graph.py build
python specs/001-mapa-agentes-odoo/dynamic/execution_graph.py build
```

En los selectores heredados `#cases/...` se busca por el identificador de
caso de la colección. `#agents/<id>` y `#tools/<id>` apuntan a IDs de
registros, no a índices del array. Las referencias de registros web se
resuelven por contexto, categoría y clave. Verificar los selectores en
sus tipos de artefacto. Una comprobación que solo valide el nombre del
archivo no detecta que el elemento apuntado haya desaparecido.
