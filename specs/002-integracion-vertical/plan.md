# Plan · Integración vertical de Odoo 20

1. Construir un índice consultable con grafo semántico, grafo dinámico,
   enlace entre grafos, catálogo, inventario, seguridad y referencias
   verificables. Mantener el ID estable de relación y una ocurrencia de
   evidencia versionada. Reutilizar la lógica determinista de hechos
   empresariales y el resultado de la adjudicación.
2. Ejecutar una prueba de laboratorio con registros de ventas, compras,
   inventario y contabilidad identificados por un prefijo único. Cubrir
   éxito, denegación, parcialidad, rollback, concurrencia y acuse
   externo sin efecto demostrado. Consultar SQL con una conexión
   independiente y limpiar solo los registros propios.
3. Dar al agente acceso temporal a una acción nativa de solo lectura,
   limitada al usuario, compañía e IDs de ejecución del ensayo. La
   comparación usa un turno por brazo, un modelo nativo común y las
   mismas observaciones fuente. Registrar selección, respuesta, coste
   agregado observado y errores, incluido el caso de saldo insuficiente.
4. Vincular las siete familias con sus evidencias originales y
   clasificar el alcance por ejecución y campo. Verificar el informe,
   los localizadores y la guarda contra consulta por otro principal.

## Constitución y guardas

I–III y XI requieren pruebas sobre Odoo real, relaciones explícitas y
un contrato versionado de consulta. IV y V mantienen deterministas la
extracción y las comprobaciones, y aplican un turno aislado por brazo.
VI–IX requieren separar autorización, confirmación y efecto, y mantener
huellas de referencia y cero egress para datos ajenos al fixture.
XII–XIV requieren regresiones automatizadas, comparación pareada,
documentación del alcance y trazabilidad. X se cubre en el prototipo
con una consulta legible por agente y operador.

La demostración usa `inv00_lab`, registros propios sintéticos, la
compañía activa del laboratorio y un receptor de loopback. Guardas
fijadas antes de ejecutar: cero escrituras de consulta, cero
atribuciones demostradas incompatibles con testigos, cero registros
de ensayo restantes, cero llamadas LLM para la captura de negocio,
dos turnos de explicación como máximo y sin comprar créditos.
