# Modelo documental del mapa · INV-00

| Entidad | Atributos en el inventario | Relación |
|---|---|---|
| Ruta | Familia de entrada, secuencia, contexto y límite | Recorre uno o varios puntos. |
| Punto | ID `PI-NN`, símbolo o superficie, compilación heredada de E1, categoría, evidencia y límite | Puede participar en varias rutas. |
| Evidencia | ID `E1`–`E34`, origen, entorno, método, fecha implícita en la fuente y resultado | Respalda uno o varios puntos. |
| Incertidumbre | ID `U1`–`U4`, alcance, condición de cierre y responsable por rol | Delimita los puntos a los que afecta. |
| Addon | Nombre técnico, estado en la base, ruta resuelta, manifiesto, huella y dependencias | Enlaza la fila del catálogo con sus declaraciones mediante `addon`. |
| Declaración | Ruta relativa al addon, símbolo, línea si se conoce, tipo y detalles estáticos | Puede aportar candidatos de extensión al mapa. |
| Nodo semántico | ID estable en la captura, tipo, etiqueta, compilación y evidencias | Vincula registros de configuración, elementos estructurales y observaciones. |
| Relación semántica | Origen, destino, tipo, compilación y procedencia | Distingue dependencias de addon, relaciones del ORM, capacidades declaradas y efectos observados. |
| Paso de ejecución | Caso, orden lógico, punto de Odoo, tipo, observación y referencia de la traza | Enlaza el paso siguiente y los pasos que comparten un ID de llamada dentro del caso. |
| Herramienta | ID/registro, nombre MCP/AI, modelo, estado, flags de lectura y exposición | Se une al productor fuente por XML ID y al nodo de ejecución por nombre/ID de llamada. |
| Productor | Addon, archivo, símbolo, línea, huella y forma de salida | Acredita declaración fuente; no implica que la ejecución ocurra. |
| Efecto | Clase, destino, persistencia, alcance directo/indirecto/externo, reversibilidad e idempotencia | Se enlaza con la herramienta o ruta que lo origina y con el estado antes/después si fue observado. |
| Control de efecto | Identidad, permisos, compañía, confirmación, dominio, validación y transacción | Describe la frontera efectiva; anota las diferencias entre chat nativo, automatización y MCP. |
| Principal | Usuario interno/portal/público, invitado, usuario de automatización o titular de token OAuth | Identidad efectiva por ruta y cómo se reconstruye o restaura. |
| Control de seguridad | ACL/regla de registro, grupo de acción, compañía, token, confirmación, sudo o validación de callback | Recurso protegido, operación, punto de ejecución, evidencia y límite de cobertura. |
| Superficie de riesgo | Ruta pública, acción configurable, egress, automatización, fuente o cliente externo | Condición, impacto potencial, controles existentes, prioridad de investigación y estado de prueba. |
| Estado de evidencia | Declarado, fuente trazada, configurado, observado o sin prueba | Impide elevar una capacidad estática a efecto confirmado. |

Cada punto debe enlazar una evidencia y describir su frontera. La concordancia
de huellas vincula código actual y evidencia histórica para los archivos
comparados. Todo cambio de compilación o de conjunto de módulos requiere
revalidar el alcance de las afirmaciones afectadas.

El catálogo de herramientas enlaza entradas configuradas con métodos fuente y
separa las funciones heredadas, helpers y métodos de addons desinstalados o no
resueltos. Los efectos indirectos de un modelo destino o de una automatización
solo se agregan cuando su configuración y recorrido están identificados.
