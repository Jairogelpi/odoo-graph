# Plan

El addon usa herencia de registro de Odoo para acotar la ejecución de la herramienta y observar la escritura ORM. La sonda usa la API MCP y el endpoint nativo de callback, con completaciones sintéticas locales. Un diario PostgreSQL confirma metadatos de intentos en un cursor independiente. Un marcador insertado con la escritura verifica si su savepoint sobrevivió. Un lector SQL independiente verifica versión y valor en la sonda. Se compara contra ejecuciones con la inscripción desactivada.

Se descarta parchear la clase en un shell para cubrir tráfico HTTP. Se acota la observación al punto de escritura real para evitar forzar un flush que altere la unidad experimental.

## Constitution Check

| Principio | Aplicación y verificación |
|---|---|
| I, II | Código del build local, endpoints nativos, addon y experimentos reproducibles |
| III, IV | Hechos con alcance completo y reglas deterministas, sin cambio incremental del grafo |
| V, VI | Completaciones locales controladas, confirmaciones nativas y permisos intactos |
| VII, VIII | Inscripción explícita, minimización, controles de lectura y estados desconocidos |
| IX | Cambios empresariales limitados a fixtures eliminables, con casos de rollback |
| X | Prueba de laboratorio sin interfaz de usuario |
| XI, XII | Fronteras declaradas, pruebas adversariales y CI offline |
| XIII | Decisión acotada por familia tras contrastar el testigo |
| XIV | Especificación, plan, tareas e informe enlazados |
