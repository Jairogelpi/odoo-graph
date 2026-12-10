# INV-00.12 · Decisión provisional de viabilidad

Se evaluaron las 120 dimensiones de la auditoría. La
[matriz consultable](viability.json) registra **21 GO**, **54 CONDITIONAL
GO** y **45 NO-GO**. Los GO permiten usar evidencia de observación para
investigación interna en el ámbito probado. Un CONDITIONAL GO exige
demostrar el mecanismo y sus controles en la modalidad objetivo. NO-GO
significa que la evidencia actual no justifica ofrecer esa capacidad.
Cada ficha señala qué resultado permitiría reconsiderarla.

| Superficie | Docker / instalación autogestionada | Odoo.sh | Odoo Online |
|---|---|---|---|
| Lectura de configuración y dependencias, PI-01/10/11/19 | GO de investigación en la muestra observada. Extensión o mutación condicionadas. | Lectura administrativa histórica E26. Configuración de otras bases y canales condicionada. | E33 acredita lectura web en demo. Configuración y permisos de base privada condicionados. |
| Chat, confirmación y trazas, PI-02–06/13/16–18/24 | Observación de rutas acreditadas. Extender, interceptar y gobernar una ruta concreta requiere pruebas del addon y usuario. | Condicionado a versión, addons y acceso del build. | NO-GO para addons personalizados. Recorridos nativos y extracción externa condicionados a T015. |
| Automatización, campos y acciones, PI-07/08/14/15/21/22 | GO de investigación para casos comprobados. Efectos y confirmación de nuevas acciones condicionados. | Módulos detectados históricamente. Ejecución, cron en entorno de ensayo y permiso requieren prueba. | Disponibilidad según plan, neutralización y módulo. Validar el disparador, identidad y efecto en base privada. |
| MCP y API externa, PI-09/23 | Lectura MCP y revocación verificadas. Escritura por MCP y acceso JSON-2 de una aplicación propia condicionados. | Condicionado a catálogo y permisos efectivos en el build. | Discovery disponible en demo. MCP autenticado queda sujeto a T015. JSON-2 queda condicionado al plan y contrato documentados. |
| Seguridad y atribución, PI-12/20 | GO de investigación en denegaciones y efectos demostrados. NO-GO para bloqueo, interceptación o reversión universal. | Revalidar compañía, rol y efectos en el build con acceso autorizado. | Revalidar con principal real de prueba y una interfaz autorizada para observar efectos. |
| Versionado y restauración, S09 | Antecedente experimental válido para `ai_version_control` 20.0.1.1.0 y sus objetos ensayados. | Condicionado a instalar y comprobar un addon soportado y sus procesos de recuperación. | NO-GO para el addon personalizado. Posibilidades nativas de la modalidad por verificar. |

El catálogo no autoriza a montar una capa que intercepte todos los turnos o
escrituras. Una guía visual que señale efecto, permiso y evidencia puede
investigarse con el corpus existente. Antes de ofrecer una funcionalidad
crítica debe quedar respaldada por la prueba pertinente, el mecanismo de
autorización y la decisión aplicable al despliegue. Antes de cerrar INV-00
quedan T015, las verificaciones activadas por el alcance definitivo, el
benchmark y la revisión de publicación y de cierre humano.
[Auditoría](../audit/README.md) · [Validación](validation.md)

La escritura interactiva debe considerar cambios posteriores a la vista
previa. C09-01 demuestra que el filtro solo por ID permitió sobrescribir
un valor intermedio. La precondición de valor original protegió el
escenario ensayado. La promoción de una capacidad de escritura requiere
un control de frescura adecuado para el modelo y los efectos que se ofrecen.
[Evidencia C09-01](preview-conflict.json)
