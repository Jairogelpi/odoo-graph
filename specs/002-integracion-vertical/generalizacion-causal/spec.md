# INV-00.13.3 · Generalización causal y resiliencia

Base 39da22c4b4620dad3bf5020061b6e47cc530ce6c. Constitución 1.0.0.

- R1. Un operador del laboratorio puede consultar ejecuciones y efectos de chat, reanudación, acción síncrona, cron y campo IA con identidad y límites explícitos. Las hipótesis que sobrevivan a las pruebas se documentan por familia.
- R2. Comprobar cambios directos e indirectos, campos y registros múltiples, relaciones, creación, eliminación y operaciones diferidas. Verificar los resultados con lecturas independientes. Restringir el alcance experimental mediante inscripción explícita.
- R3. Separar actor solicitante, principal de ejecución, principal ORM, principal de flush, controles observados, identidad de operación, persistencia histórica y estado actual. La falta de evidencia conserva estado desconocido.
- R4. Probar caídas, indisponibilidad y contención del almacén, medir huecos y duplicados y establecer qué se puede reconciliar.
- R5. Conectar diario, marcadores, verificador y ExecutionIndex con autorización vigente por actor, compañía, registro y campo. Evitar valores, instrucciones, credenciales y volcados privados en Git.
- R6. Medir concurrencia y sobrecoste con calentamiento, orden equilibrado, distribución de latencias, conexiones, espacio, WAL y discrepancias. Mantener cerradas las reservas y las declaraciones de producción y alojamiento externo.

Una atribución histórica positiva requiere una observación preparada, un marcador equivalente confirmado y una versión terminal verificada al confirmar la transacción. La continuidad actual se decide por separado. Desconocido es el resultado esperado ante un hueco, una escritura fuera del alcance o un testigo insuficiente. La decisión final incluye una matriz de capacidades y un alcance comprobable para Explorer v0.1.
