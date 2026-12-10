# INV-00.11 · Validación y estado de T015

| Afirmación | Oráculo y evidencia | Estado |
|---|---|---|
| Lectura IAP y recuperación nativa | E27, recuperación sintética y herramienta de lectura seleccionada por el proveedor. | Verificada dentro de ese ensayo. |
| Confirmación y cambio con proveedor real | E31, estado de espera, confirmación única y lectura tras commit por otra conexión. | Verificada desde Shell, con transporte síncrono y fixture acotado. |
| Revocación entre propuesta y ejecución | E13/E23, rechazo ORM y valor previamente observado conservado. | Verificada en los casos locales con los proveedores y rutas documentados. |
| Cambio de valor antes de aprobar | C09-01, preview nativa, modificación confirmada en otra transacción y comprobación SQL tras invocar la rama de aprobación. | El ID solo permitió sobrescribir el cambio intermedio. La precondición de valor original lo conservó en el caso ensayado. |
| Trabajos y efectos externos | E19/E23, worker real y receptor de HTTP de laboratorio. | Evidencia aceptada en los escenarios reportados. Las integraciones de negocio no examinadas conservan su propio límite. |
| Odoo.sh | E26 acreditó SSH/ORM y saldo cero en la consulta histórica. El 2026-12-10 el login web respondió HTTP 200 y dos reintentos de SSH expiraron antes de autenticarse. | No se obtuvo una nueva lectura ORM ni se validó ejecución, permisos o canales en el nuevo intento. |
| Odoo Online | E33 verificó sesión web y discovery en la demo, y recibió 401 sin credencial MCP. | Falta una base privada de pruebas para lectura autenticada, revocación y efectos. |
| Reproducción offline | El verificador local resuelve 4.908 selectores y regenera ambos grafos en un directorio temporal. | Ejecutado localmente. El workflow queda listo para ejecutarse en cuanto el propietario apruebe publicar estos cambios. |
| Valor del grafo y recuperación | Preflight de tres fixtures públicos, cada uno por tres rutas de acceso. | Nueve lecturas correctas con oráculo congelado y cero llamadas a modelos. El ensayo A/B/C con agentes sigue pendiente. |

## Condiciones para T015

Usar entornos de prueba autorizados y conservar la configuración. Identificar
versión, plan y módulos. En la modalidad donde estén habilitados, verificar
sesión interna e invitada, MCP autenticado de solo lectura y su revocación,
permisos por compañía y un turno con efecto sintético confirmado. Verificar
pre/post mediante una interfaz permitida. Si el entorno está neutralizado
o carece de un canal, conservar la restricción como resultado de ese caso.

El intento reciente sobre Odoo.sh no altera E26. Si el SSH sigue inaccesible
se necesita un build de desarrollo alcanzable o acceso alternativo
autorizado. No se asigna a la demo pública la función de la base privada.
[Seguimiento anterior](../compatibility/follow-up.json) · [Criterios](../audit/remaining-phases.md)

## Preflight del benchmark

`python tools/benchmark_preflight.py` verifica tres fixtures públicos
conocidos, incluido el caso de revocación, por lectura del archivo de
traza, consulta de grafo y selección de un fragmento señalado por el grafo.
El programa comprueba que las tres trayectorias pueden alcanzar el mismo
oráculo. Los tiempos y bytes de este programa son únicamente telemetría
local del transporte. No representan latencia, tokens ni éxito de agentes.
[Resultado](benchmark-preflight.json)

La ejecución confirmatoria requiere reserva custodiada, modelo y versión
declarados, autorización de uso de corpus, presupuesto y reglas congeladas
según el [protocolo](../audit/benchmark.md). No se abrieron tareas reservadas.
