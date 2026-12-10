# INV-00.11.05 · Extracción de hechos empresariales reales

**Decisión provisional.** Es viable extraer hechos tipados y trazables
sin LLM para las rutas instrumentadas de Odoo Enterprise
`20.0+e-20261202`. La extracción usa observaciones estructuradas del
runtime y testigos de estado. Falta demostrar atribución automática
sobre rutas arbitrarias, otras compilaciones y los alojamientos
pendientes. Se conservan `8c9a06b`, las guardas anteriores y sus
resultados. El grafo fijo y las relaciones explícitas siguen como
candidatos de investigación.

## Cobertura de casos

Se procesaron 12 casos históricos y dos operaciones nuevas. Una
operación nueva aporta tanto la aceptación como el estado desconocido
del efecto. Los datos de negocio de las pruebas son sintéticos y
las operaciones se ejecutaron sobre Odoo real. El
[registro estructurado](summary.json) contiene 75 observaciones con
fuente, selector, hash, identidad observable y fase.

| Caso solicitado | Hecho extraído y alcance |
|---|---|
| Lectura autorizada | E27 registró una lectura nativa de metadatos de moneda con IAP real y acceso de lectura. [Traza E27](../dynamic/iap-native-turn.json) |
| Escritura autorizada | E31 registró propuesta, confirmación y escritura persistida con el solicitante restaurado. En la prueba adicional se observó, por separado, la comprobación efectiva de permiso del actor antes de escribir. [Traza E31](../dynamic/iap-confirmed-turn.json) |
| Escritura denegada | E15 registró `AccessError`, resultado de fallo y valor intacto dentro del ensayo de confirmación. [Trazas E15](../dynamic/native-turn.json) |
| Revocación entre propuesta y confirmación | E23 registró permiso revocado, token de aprobación consumido, resultado fallido y categoría intacta. El identificador y el ámbito exactos del actor no están en el marcador. [Marcador HTTP](../compatibility/http-results.txt) |
| Modificación concurrente | C09-01 observó desde otra conexión un cambio intermedio confirmado. La rama por ID lo sobreescribió. Con el filtro adicional la herramienta conservó ese cambio. [C09-01](../closure/preview-conflict.json) |
| Ejecución parcial | E23 registró una herramienta con éxito y otra con fallo. SQL observó las dos escrituras en la transacción de prueba. La persistencia posterior de esas escrituras queda desconocida. [Marcador HTTP](../compatibility/http-results.txt) |
| Rollback | El informe E23 registra que el caso nativo de excepción MCP conservó el valor original. Se importa como informe histórico con alcance de prueba. [Atribución E23](../compatibility/README.md#u4--atribución-empresarial) |
| Persistencia tras commit | Se cotejaron E31 y el nuevo testigo SQL. El valor observado y el autor coinciden dentro de cada ejecución acreditada. [E31](../dynamic/iap-confirmed-turn.json) · [Testigos](summary.json) |
| Automatización programada | E19 registró un worker real, relación cron–sesión y lectura confirmada desde otra conexión. El proveedor era un simulador local. [E19](../dynamic/worker-cron.json) |
| Campo IA sin sesión persistida | E19 registró valor en la transacción, cero despachos de herramientas y ausencia de sesión persistida. El ensayo revirtió su transacción. [Rutas directas](../dynamic/direct-paths.json) |
| Subagente | E13 registró vínculo del hijo, espera de confirmación del hijo y vuelta de las dos sesiones a `ready`. La transcripción carece de una escritura de negocio correlacionada. [Rutas verificadas](../dynamic/verified-paths.json) |
| MCP | E11 registró lectura de 17 metadatos bajo la identidad del token con ámbito MCP y rechazo tras revocar. La identidad concreta queda en la captura original. [Rutas verificadas](../dynamic/verified-paths.json) |
| Aceptación técnica externa | El receptor local confirmó la entrada correlacionada con la categoría y devolvió 202 en el caso de acuse. [Comparación independiente](summary.json) |
| Efecto externo confirmado | En el otro caso, el receptor confirmó la aplicación en su base SQLite. Una conexión distinta encontró la fila correspondiente y verificó el efecto. [Comparación independiente](summary.json) |
| Efecto externo desconocido | La conexión independiente encontró la entrada aceptada y ningún recibo de aplicación al cierre de la observación. El estado demostrable de la aplicación es desconocido. [Comparación independiente](summary.json) |

## Prueba adicional y límites de atribución

Sobre `inv00_lab`, un actor no superusuario comprobó el permiso
efectivo de escritura e invocó la rama nativa de actualización
confirmada sobre una categoría temporal. Se añadió el webhook por la
ruta nativa desde una acción transitoria. Odoo ejecutó la salida tras
el commit. El experimento instrumenta la ejecución a nivel de método.
La selección espontánea de una herramienta por el agente se conserva
en la traza histórica de IAP, con otro ID de ejecución.

| Testigo independiente | Recepción con aplicación | Recepción pendiente |
|---|---|---|
| PostgreSQL después del commit | Nuevo nombre y escritor confirmados | Nuevo nombre y escritor confirmados |
| Receptor controlado | Aceptación HTTP 200 | Aceptación HTTP 202 |
| Aplicación en el receptor | Fila aplicada y correlacionada | Desconocida al cierre |

En cada operación se observó el ID de la transacción raíz y, dentro
de ella, el ID de la versión de fila (`xmin`) en la escritura
preparada. Un intento intermedio se detuvo al equiparar esos dos IDs.
En la captura final fueron distintos en ambas operaciones. Se
verificó continuidad entre la versión de fila preparada y la leída
después desde SQL independiente. La evidencia distingue así el
alcance de la transacción de la identidad de la fila. La compañía
corresponde al contexto activo de la operación. SQL pudo contrastar
la compañía predeterminada del escritor, y la categoría es un objeto
compartido sin compañía de propiedad en el ensayo.

| Medida prerregistrada | Resultado |
|---|---:|
| Comparaciones con oráculo independiente | 6/6 |
| Hechos decidibles correctos | 5/5 |
| Desconocidos correctamente conservados | 1/1 |
| Errores de atribución en los dos casos nuevos | 0 |
| Falsas verificaciones ante los testigos | 0 |
| Tiempo de extracción de las 75 observaciones | 9,138 ms |
| Mediana de la consulta de control / testigo SQL | 0,373 / 0,658 ms |
| p95 del testigo SQL, 12 pares | 0,880 ms |
| Coste de inferencia del ensayo Odoo | 0 USD |

Los dos casos finales generaron dos peticiones a loopback. La consulta
de limpieza encontró cero categorías de prueba y los contenedores
conservaron el estado saludable. Las latencias totales de las dos
operaciones instrumentadas fueron 144,15 y 36,78 ms. El control mide
el coste observado de leer testigos. Los cambios de rendimiento
en producción requieren una comparación propia.

Las 75 observaciones no constituyen una muestra verificada por 75
oráculos independientes. La precisión y la cobertura medidas
corresponden a los seis contrastes de la prueba nueva. Los históricos
se clasifican con su procedencia y sus límites. Una conclusión
contextual solo afirma lo verificable para la operación exacta y el
instante observado. En particular, el efecto eventual después del
acuse HTTP queda abierto.

## Verificador y adjudicación histórica

El verificador evalúa por separado la identidad, el ámbito, el permiso
explícito, el resultado de la herramienta, la persistencia y el
efecto del receptor. La persistencia nueva requiere que el dato
preparado en la operación coincida con la lectura externa al commit
y con el escritor. El efecto externo exige un recibo de aplicación
correlacionado. Un permiso contemporáneo se verifica por su propio
control, con el actor y compañía de la operación.

Las siete pruebas de regresión ejercitan concesión y denegación
explícitas, conflicto sobre una misma autorización, discrepancias de
ámbito, éxito de herramienta sin prueba de persistencia y acuses
sin efecto confirmado. La contradicción se inyectó en el conjunto
de hechos de prueba. Los oráculos nuevos no presentaron una
contradicción de fuentes sobre una misma proposición.

Las 28 alternativas retrospectivas equivalían a nueve conjuntos
distintos de afirmación y citas. Un modelo evaluador distinto del
lector original revisó esos nueve conjuntos en dos sesiones ciegas
con orden diferente y tres controles negativos por sesión. Ambas
sesiones consideraron suficientes los nueve conjuntos y rechazaron
los controles, lo que cubre las 28 instancias originales. La revisión
automatizada costó **0,037008 USD** y solo recibió fragmentos
ficticios. Es una adjudicación independiente del lector y de la
puntuación previa, con réplica en el mismo modelo evaluador. La
revisión humana independiente queda fuera de esta medición. La
puntuación histórica estricta sigue en **31 de 112**. [Adjudicación y controles](summary.json) · [Modelo evaluador](https://platform.claude.com/docs/en/models/sonnet-4-6/overview)

## Continuación y reproducción

El resultado justifica ampliar la instrumentación selectivamente a
casos en los que falte un testigo de identidad o efecto, sin reabrir
la optimización genérica de recuperación. Los permisos de corpus,
procesamiento remoto y redistribución, y las limitaciones de Odoo.sh
y Odoo Online, se conservan según los registros previos.
[Publicación](../closure/publication-review.json) · [Alojamiento](../closure/validation.md)

- Ejecutar `python tools/test_inv00_business_facts.py`.
- En el laboratorio de Docker autorizado, pasar
  `tools/probe_inv00_business_receiver.py` a Odoo Shell sobre
  `inv00_lab`. Guardar la línea `INV00_BUSINESS` fuera del
  repositorio, con los identificadores reales de fixture bajo
  control local. El ensayo requiere los módulos nativos del laboratorio.
- Ejecutar `tools/run_inv00_business_facts.py` con los registros
  privados y el resultado de `tools/adjudicate_inv00_business_history.py`.
  La salida pública incluye localizadores y hashes. Las
  categorías, los IDs de actor, las compañías numéricas, los IDs
  de transacción y los correlativos de la captura nueva permanecen
  en el testigo local.
