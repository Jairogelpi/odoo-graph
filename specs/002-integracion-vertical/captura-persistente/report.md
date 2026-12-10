# Resultado de INV-00.13.2

Ensayo del 10 de diciembre de 2026 sobre Odoo Enterprise 20.0+e-20261202 en Docker, PostgreSQL 17 y la base de laboratorio `inv00_lab`. Dos workers HTTP y un worker cron. La inferencia fue simulada por un proveedor local que no conservó las solicitudes. Las rutas de MCP y del callback, la firma del callback, la delegación, el scheduler y el ORM fueron los nativos.

## Decisión por familia

| Familia | Evidencia nueva | Alcance habilitable |
|---|---|---|
| MCP | Escritura y denegación observadas en el worker HTTP. SQL verificó ambos estados. | Escritura de la herramienta y campo inscritos. Denegación a la entrada de la herramienta; denegaciones anteriores al despacho quedan fuera. |
| Automatización | Regla nativa, tres callbacks HTTP firmados, llamada correlacionada y efecto confirmado. | Escritura de la herramienta inscrita durante el callback. |
| Subagente | Llamada delegada y callbacks HTTP, relación padre-hijo y escritura confirmada. | Escritura de la herramienta inscrita durante la finalización delegada. |
| Acción IA síncrona | La herramienta del ensayo escribió indirectamente vía ORM. Testigo SQL positivo y diario sin eventos para esa operación. | Atribución deshabilitada. |
| Cron | El scheduler ejecutó esa acción síncrona en el worker cron. Testigo SQL positivo y diario sin eventos para esa operación. | Atribución deshabilitada. |
| Campo IA | El llenado nativo persistió el valor de un campo temporal. Testigo SQL positivo y diario sin eventos para esa operación. | Atribución deshabilitada. |
| Chat interactivo | Evidencia histórica de INV-00.13. La aceptación interactiva completa queda pendiente en el addon. | Atribución deshabilitada como familia validada. |

El callback de automatización devolvió el identificador de escritura del solicitante en `write_uid`. El caso anterior, con otro entorno predeterminado de transacción, había observado el superusuario. El verificador de esta fase prescinde de ese campo para atribuir y los tests verifican la divergencia entre la identidad de la escritura y la del flush.

## Contrastes independientes

- Cambios positivos en 18/18 escrituras no contendidas previstas para captura. Incluye MCP, callback, subagente, prueba posterior a la reconstrucción del registro y 14 llamadas de la condición instrumentada del ensayo de rendimiento (dos de calentamiento).
- Denegación MCP registrada en otro proceso. El testigo conservó valor y versión. El mismo valor en una llamada posterior produjo un intento exitoso sin escritura observable de ese campo.
- En el ensayo concurrente, dos peticiones MCP compitieron con el mismo usuario, pedido y valor. Una finalizó con éxito y se atribuyó a la versión final. El control con una segunda transacción que reescribió el mismo valor y el mismo `write_uid` conservó el marcador previo y dejó la atribución de la versión final como desconocida.
- El rollback completo conservó la observación preparada y PostgreSQL devolvió estado abortado. El rollback a savepoint conservó la observación y confirmó la transacción principal, pero se perdió el marcador transaccional. En ambos casos el testigo SQL conservó la versión inicial. El segundo caso sigue siendo desconocido para un lector que solo disponga del diario y del estado de la transacción principal.
- Se conservó el número de entradas del diario (214 antes y 214 después de reiniciar todos los procesos de la aplicación). La siguiente sonda volvió a observar operaciones HTTP. Durante la sonda, un cambio temporal de esquema y la preparación de una automatización reconstruyeron el registro. La escritura posterior a la reconstrucción conservó la captura.
- La sonda verificó el acceso del actor autorizado y rechazó la consulta por otro actor, por un usuario sin acceso al pedido, con elevación y para un tipo de evidencia ajeno. Las pruebas offline también cambian la compañía, el campo, la identidad de la operación y la versión del testigo.
- Cero atribuciones positivas indebidas y cero omisiones en las escrituras no contendidas del alcance probado. Tres brechas de cobertura demostradas en las rutas negativas. Se observaron conflictos de serialización entre peticiones concurrentes, sin atribuirles un efecto. La pérdida de eventos por caída abrupta o saturación del almacén queda sin cuantificar.

## Medición

| Condición | n | Mediana | p90 |
|---|---:|---:|---:|
| MCP con módulo instalado e inscripción desactivada | 12 | 77,93 ms | 109,63 ms |
| MCP con captura inscrita | 12 | 82,36 ms | 112,02 ms |

Dos pares de calentamiento excluidos y orden alternado por pares. Diferencia de medianas de 4,43 ms en la ejecución final. Una ejecución anterior arrojó una diferencia de 33,35 ms, por lo que la serie no permite estimar el coste bajo carga representativa. PostgreSQL midió 55.368 bytes en 72 filas del diario y 18.456 bytes en 20 filas de marcadores durante la sonda, excluyendo índices, WAL y espacio libre.

## Reproducción

El addon está en `addons/odoograph_capture_lab`. Instalarlo en la base de laboratorio mediante el despliegue local del workspace. Copiar `tools/probe_inv00_persistent.py` y `tools/probe_inv00_vertical_live.py` al mismo directorio privado del contenedor. Pasar al shell de Odoo para `inv00_lab` la siguiente instrucción, adaptando la ruta al directorio utilizado:

```python
import runpy
runpy.run_path("/tmp/odoograph-capture-probe/probe_inv00_persistent.py", init_globals={"env": env})
```

La sonda abre un transporte en loopback, restaura la configuración y elimina los registros sintéticos que crea. Emite un resumen agregado. Las filas del diario y del marcador permanecen en la base privada con caducidad diaria de siete días. El CI ejecuta `python tools/test_inv00_persistent.py` sin acceso a las capturas.

## Límites

La inscripción se limita a registros sintéticos seleccionados por el operador en `inv00_lab`, un campo y la variante de herramienta con dominio exacto por ID. El diario conserva referencias técnicas y metadatos de identidad, compañía, proceso, transacción y versión. Los valores del campo, las credenciales, las completaciones y los argumentos de herramienta se excluyen del almacenamiento. El marcador confirma que sobrevivió su operación de almacenamiento y el testigo confirma si la versión persiste al consultarla. Los bytes de evidencia y sus referencias deben permanecer privados, pendientes de autorización de redistribución.

El diario y el marcador comparten PostgreSQL y el administrador del laboratorio. La procedencia se apoya en ese perímetro de confianza. La autenticación de la fuente frente a un administrador hostil, la captura de reanudaciones interactivas y efectos externos, las denegaciones anteriores al despacho, las operaciones de varios registros por herramienta y las pérdidas durante fallos de infraestructura quedan pendientes. Una consulta sin evidencias devuelve desconocido. La reserva confirmatoria permanece cerrada. La evidencia de alojamiento se limita a Docker local.
