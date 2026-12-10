# INV-00.08 · Catálogo de integración

El [catálogo JSON](catalog.json) reúne 24 superficies de Odoo 20 con su
contrato, símbolos, evidencia y límite de cobertura. Para cada punto indica
qué se puede observar, extender, modificar, interceptar o bloquear. Un
valor nulo indica que esa capacidad no quedó demostrada para el punto.

| Si Odoograph necesita… | Superficies verificadas | Límite |
|---|---|---|
| Invocar una herramienta autorizada desde un cliente externo | PI-09. MCP, lectura autenticada y revocación verificadas en Docker. | La identidad es la del titular de la credencial. La demo Online confirmó el descubrimiento y el rechazo sin credencial. |
| Consultar o configurar capacidades nativas | PI-01, PI-07, PI-08, PI-10 y PI-13. Agentes, reglas, acciones, fuentes y subagentes. | La exposición depende de los addons activos, grupos, compañía y permisos de registro. |
| Observar contexto, pausas, llamadas y resultados de un turno | PI-03, PI-05, PI-06, PI-08 y PI-11. El ensayo histórico ejercitó herencia de modelo y E31 reconstruyó un turno IAP con escritura. | Los métodos privados dependen de la compilación. Las rutas directas y los campos IA pueden omitir el despacho de chat. |
| Impedir una acción concreta | PI-05, PI-07, PI-09, PI-12 y PI-13. Confirmación, configuración, revocación, grupos y compañía se verificaron en sus escenarios. | No se demostró un control global que intercepte todos los efectos. MCP y las automatizaciones tienen reglas de confirmación propias. |
| Verificar qué cambió | PI-20. Comparar el estado antes y después, tras confirmar la transacción, y consultar el receptor si hubo salida externa. | El resultado de la herramienta y el estado empresarial pueden divergir. |
| Leer modelos desde otro servicio | PI-23. JSON-2 y métodos públicos del ORM según la documentación oficial. | Depende del plan, permisos y métodos de la base. El catálogo registra esta superficie como documental. |
| Extender la interfaz | PI-02, PI-16, PI-21 y PI-24. Declaraciones, compositores y registros capturados por addon. | La disponibilidad de un registro no valida compatibilidad futura con cada componente privado. |

## Compatibilidad por alojamiento

| Modalidad | Puede apoyarse en esta evidencia | Comprobación pendiente |
|---|---|---|
| Docker local | Configuración nativa, ORM, MCP, herencia de modelos en ensayos históricos y trazas de los turnos documentados. | Verificar cualquier addon o política nueva en su instalación concreta. |
| Odoo.sh | Acceso SSH y consulta ORM en el build de referencia. El mecanismo de módulos se documenta para esa modalidad. | Despacho, escritura y permisos de los canales no ejercitados en ese build. |
| Odoo Online | En la demo oficial 20.0+e se consultaron agentes con sesión web y se comprobó descubrimiento OAuth/MCP. Las integraciones deben usar capacidades nativas o interfaces habilitadas por el plan. | Validar módulos, credenciales, reglas y efectos en una base privada de pruebas. |

La correspondencia con PI-01 a PI-22 hereda las evidencias del
[mapa inicial](../research.md#mapa-de-puntos-de-integración). PI-23 añade la
API JSON-2 y PI-24 la extensión web. Las consultas de módulos y rutas en
ejecución están en [inventario](../inventory/README.md), los permisos en
[seguridad](../security/README.md) y los efectos en [INV-00.06](../effects/README.md).

Fuentes de contrato para las superficies documentadas.

- [ORM y herencia de modelos](https://www.odoo.com/documentation/20.0/developer/reference/backend/orm.html)
- [API externa JSON-2](https://www.odoo.com/documentation/20.0/developer/reference/external_api.html)
- [Servidor MCP](https://www.odoo.com/documentation/20.0/applications/productivity/ai/mcp_server.html)
- [Restricciones de Odoo Online](https://www.odoo.com/documentation/20.0/administration/odoo_online.html)

La documentación de JSON-2 especifica el plan Custom y la consulta de
modelos y métodos disponibles mediante `/doc`. La mera existencia de una
sesión de cliente web no verifica acceso a JSON-2.
