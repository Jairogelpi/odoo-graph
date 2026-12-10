# INV-00.09 · Estado, persistencia y versionado

Se contrastaron las trazas nativas con los resultados previos de VC-01 y
VC-02. El registro final de VC-02 contiene **71 pruebas, 0 fallos y 0 errores**
para `ai_version_control` 20.0.1.1.0 sobre `20.0+e-20261202`. Los
escenarios de actualización y recuperación usaron módulos de laboratorio
para simular proveedores y provocar interrupciones. Se preserva esa
delimitación al reutilizar los resultados.

| Estado u objeto | Identidad y frontera | Qué se puede recuperar según la evidencia | Qué queda sin acreditar |
|---|---|---|---|
| Configuración `ai.agent` y `ai.skill` | Identidad por modelo, registro y XML ID cuando existe. Las relaciones también pueden cambiar desde el otro extremo. | VC-02 registra instantáneas y conflictos, compara y restaura la configuración soportada. Una revisión nueva conserva el historial. | Soporte nativo equivalente sin el addon. Portabilidad a otras compilaciones y modalidades. |
| Dependencias y XML ID | Odoo resuelve referencias e instala, actualiza o limpia registros del módulo. | En VC-02 se observaron actualizaciones sucesivas, desinstalación de dependencia y conflicto al retirar un XML ID. El cambio de identidad crea otro registro y exige reconciliación. | Restauración automática de referencias que ya no existen o traslado de personalizaciones a todo nuevo XML ID. |
| Concurrencia y modificación externa | Edición y restauración pueden partir de revisiones distintas. | VC-01 documenta el rechazo de una restauración obsoleta. VC-02 registra acciones de conflicto y recuperación tras cuatro puntos de interrupción. C09-01 verifica una modificación empresarial entre vista previa y confirmación. | Garantía genérica frente a SQL privilegiado o escritor concurrente que el addon no controla. |
| Herramientas, fuentes, permisos, compositores y automatizaciones | Respectivamente acción de servidor, fuente/embedding, grupos/reglas, compositor y regla/cron. | Inventario de configuración y dependencias. E23 prueba permiso vigente al ejecutar. | Versionado conjunto y restauración con dependencias de estas configuraciones. VC-02 versiona la configuración que declara para agente y skill. |
| Sesión, eventos y artefactos | Correlación por sesión, canal, evento, llamada y referencia de artefacto. | E15 y E31 permiten reconstruir las rondas observadas. E23 asocia grabación y artefacto en su caso. | Reproducir la sesión fielmente bajo otro proveedor, políticas de retención globales y restaurar el estado remoto. |
| Trabajos y reanudaciones | Regla y job de cron, estado de espera y asociación al resultado. | E19 deja entrega confirmada de un worker. E23 distingue señal externa, reanudación válida y efecto. | Reejecución idempotente por cada herramienta o planificador, especialmente tras pérdida de respuesta. |
| Estado empresarial | Modelo, ID, transacción y estado previo y posterior. | E31 confirma el valor tras commit por otra conexión. E23 conserva casos parciales y rollback en rutas concretas. | Reversión de una escritura ya confirmada en todos los modelos. Una compensación necesita sus permisos y oráculo. |
| Efecto externo | Entrega al receptor y registro en Odoo tienen fronteras distintas. | E23 distingue rollback local y entrega después de commit en su receptor local. | Garantía general de una sola entrega o restauración de una operación ya recibida. |

## C09-01 · Cambio confirmado entre la vista previa y la aprobación

Se crearon dos categorías sintéticas. Para cada una se obtuvo una vista
previa de la misma herramienta nativa, se confirmó un cambio intermedio
desde otra transacción y se invocó la rama de aprobación como un usuario
sin privilegios de superusuario. Para el filtro por ID, la herramienta
devolvió éxito y sustituyó el valor intermedio. Para el filtro por ID y
nombre original, la herramienta devolvió que no había registros
coincidentes y conservó el valor intermedio. El valor se verificó tras
commit desde otra conexión y se eliminaron ambos registros. Este control
de precondición cubre el campo y escenario ensayados. No mide una carrera
con transacciones simultáneas ni prueba versionado nativo general.
[Resultado](preview-conflict.json) · [Instrumento](../../../tools/probe_native_preview_conflict.py)

## Evidencias de versión consultadas

Los siguientes digest identifican los ficheros locales consultados en
`proyecto_odoo/VC-02_trabajo`. Se mantienen en el área de investigación.

| Archivo | SHA-256 |
|---|---|
| `entregables/VC-02_Informe.md` | `eef549dd4f1d69a01f59dbbd5acaa015078f3e5c5e8cb383e8ee87db223d42a4` |
| `logs/04_tests_final.log` | `75d167912b8a0261452f791fdb8d2c2987398e500acae60a30746c9705eca34f` |
| `evidencias/varios_modulos/4_cambio_xmlid.json` | `653c97daa761088ce95a04aed06491f0282837aec9f3b26cdd90d5b4bfe8b612` |
| `evidencias/interrupciones/before_reconcile_3_arranque_normal.json` | `975a7fa1a22aaccf850e506a8379d1295d4afcbbcc2bcef9c08bcfa207074ead` |
| `evidencias/actualizacion_modulo/2_tras_upgrade.json` | `5e320f51dad7422d06b658df381c0da6aa039c21862abd87ae7fafca64ef0c89` |
| `evidencias/desinstalacion/uninstall.json` | `27f8d91b2935ab2932d8a0e944646186c37f8c44087b6b4dbac29b50a993ea71` |

Se aceptan como antecedentes de comparación, restauración de configuración,
conflictos y recuperación para la versión medida. Los casos de un
traspaso entre builds compatibles, restauración de objetos excluidos y
compensación empresarial requieren escenarios propios si se incorporan a
la oferta. La integridad del historial del addon depende del ámbito
operativo y del control independiente sobre la firma y sus claves.
[Trazas nativas](../dynamic/README.md) · [Efectos externos](../compatibility/README.md#u4--atribución-empresarial)
