# Plan

Un addon separado preserva el montaje INV-00.13.2. La inscripción del operador limita usuarios, registros, campos y tareas planificadas. La herencia de los límites nativos crea el contexto causal. La observación ORM trabaja solo dentro de ese contexto y sobre firmas de campo verificadas. Se miden los flushes explícitos que usa la variante experimental y los casos ambiguos quedan deshabilitados.

La identidad lógica de la operación se conserva en un marcador transaccional. Un trigger diferido en la tabla de marcadores comprueba la versión terminal al confirmar la transacción; así, una escritura sustituida antes del commit puede conservar su marcador sin acreditar persistencia del efecto. En consultas posteriores se contrasta la versión física con un testigo nuevo. Para el análisis de fallos se usa un proceso independiente y, para el reinicio abrupto de PostgreSQL, un servicio desechable separado del laboratorio compartido.

## Constitution Check

| Principio | Comprobación |
|---|---|
| I, II | Conservación de base, código nativo verificado, herencia Odoo y fixtures independientes |
| III, IV | Proyección de estados y evidencias deterministas con identidad y límites |
| V, VI | Proveedor controlado, aprobación interactiva nativa y sobrecoste medido |
| VII, VIII | Inscripción, autorización vigente, datos mínimos y huecos explícitos |
| IX | Testigos tras rollback, sustitución y reinicio; fixtures sin impacto empresarial |
| X | Contrato de consulta experimental para Explorer |
| XI, XII | Fronteras versionadas, suites offline y sondas locales reproducibles |
| XIII | Matriz de capacidades demostradas y decisión por familia y operación |
| XIV | Especificación, plan, tareas e informe |
