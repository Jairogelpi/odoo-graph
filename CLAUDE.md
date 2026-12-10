# odoo-graph

Este proyecto se desarrolla con **Spec Kit** (Spec-Driven Development). Ninguna funcionalidad se implementa sin pasar antes por su especificación.

## Flujo obligatorio

Para cualquier funcionalidad o cambio no trivial, usa las skills de Spec Kit en este orden:

1. `/speckit-constitution`: principios del proyecto. Solo la primera vez, o cuando cambien los principios.
2. `/speckit-specify`: especificación (qué y por qué, sin tecnología). Crea la rama de la funcionalidad.
3. `/speckit-clarify` (opcional, recomendado): resuelve ambigüedades antes de planificar.
4. `/speckit-plan`: plan técnico de implementación.
5. `/speckit-checklist` (opcional): checklist de calidad de los requisitos.
6. `/speckit-tasks`: lista de tareas ejecutables.
7. `/speckit-analyze` (opcional, recomendado): coherencia entre spec, plan y tareas.
8. `/speckit-implement`: ejecuta las tareas.

Si el usuario pide implementar algo directamente sin spec, propón primero `/speckit-specify`. Para correcciones pequeñas (una errata, un bug de una línea) no hace falta el flujo completo.

## Reglas

- La fuente de verdad son `.specify/memory/constitution.md` y las carpetas de `specs/`. Léelas antes de proponer cambios.
- Si el código y la spec no coinciden, actualiza primero la spec.
- Los scripts de Spec Kit son PowerShell (`.specify/scripts/powershell`).
- Las skills de git de Spec Kit (`/speckit-git-*`) gestionan ramas y commits por funcionalidad.

## Contexto

Proyecto relacionado con Odoo 20 Enterprise, que se ejecuta en Docker desde `../odoo20` (contenedores `odoo20_app` y `odoo20_db`).
