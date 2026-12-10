# INV-00.10 · Arquitectura e integración visual

La inspección reutiliza E17. En la captura del cliente interno constan
`aiChatLauncher` y `ai.client_tools` como servicios, `configure-ai-agent`
en acciones de hilo, y los controles de aprobación automática y restricción
a recursos en acciones de compositor. Esas claves no están en el
contexto público capturado. ORM y bus aparecen en ambos contextos.
La visibilidad del registro web no determina permisos efectivos ni
la cobertura de todas las vistas públicas. [Captura de registros](../inventory/browser-registry.json)

| Recorrido | Evidencia verificable | Superficie y criterio |
|---|---|---|
| Localizar agente o herramienta | PI-01, PI-08 y consulta de agente del grafo. | Localización por modelo, XML ID y versión. Mostrar la exposición configurada por AI y MCP. |
| Iniciar y seguir el chat | PI-02, PI-03, E15, E17. | Lanzador interno, canal y sesión. Mostrar identidad de ejecución y proveniencia. No usar mensajes del bus como autoridad del estado persistido. |
| Revisar confirmación | PI-05, E15, E23, E31. | Mostrar acción, registro, valor actual y propuesto, y capacidad de aprobar bajo identidad vigente. Confirmación Shell de E31 y confirmación web simulada de E23 son casos distintos. |
| Revisar fallo y efecto | PI-06, PI-20 y E23. | Presentar intento, resultado de herramienta, evidencia de escritura/entrega y valor confirmado. Mostrar cuando la atribución es parcial. |
| Canal de invitado | PI-16, E13 y E32. | Identidad y adjuntos acotados al canal. Cualquier resumen externo debe aplicar autorización servidor. |
| Consultar o restaurar revisión | VC-01/VC-02, como extensión experimental. | Enlace a configuración, comparación y conflicto. Vista previa y comprobación de concurrencia antes de restaurar. |

## Prototipo documental

```mermaid
flowchart LR
  I[Inventario con rol y compilación] --> A[Agente y herramientas accesibles]
  A --> T[Turno con solicitante y compañía]
  T --> P{¿Hay confirmación?}
  P -->|Sí| V[Vista previa e identidad]
  V -->|Aprobar o rechazar| X[Resultado de la herramienta]
  P -->|Automatización o flujo directo| X
  X --> E[Efecto verificado, rechazado o desconocido]
  E --> F[Evidencia y límite del caso]
```

La primera vista prioriza **quién actuó**, **qué propuso Odoo**, **cómo se
autorizó** y **qué cambió**. Un fallo de herramienta puede coexistir con un
cambio parcial. Para un efecto histórico sin lectura confirmada se muestra
«Estado empresarial desconocido». La vista no ofrece un botón de revertir
hasta que exista una operación soportada y verificada. Un invitado no obtiene
el historial técnico ni adjuntos de otros canales por acceder al detalle.

## Protocolo de evaluación

Preparar casos E15/E23/E31 y un caso invitado con IDs sintéticos. Pedir a
operadores y administradores que identifiquen qué permisos aplican, qué
cambió tras aprobar y qué permanece desconocido en una ejecución parcial.
Medir corrección por respuesta, tiempo, navegación por teclado,
identificación de estados vacío/error y errores críticos de autorización.
Antes de probar, fijar un mínimo propuesto del 90 % de respuestas correctas
en identidad, intención y efecto, y cero accesos no autorizados en los
escenarios ensayados. Los resultados del fixture no sustituyen una prueba de
interoperabilidad con la versión objetivo.

Se completaron el mapa, el contraste con los registros capturados y el
prototipo documental. La evaluación con participantes y la compatibilidad
de una extensión propia por alojamiento quedan pendientes. El cliente
nativo y los componentes internos se revalidarán si se activa esa capacidad.
