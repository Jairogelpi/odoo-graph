# INV-00.13.2 · Captura persistente y atribución multiproceso

Base experimental 91ad9b6572efd9a2c29e0b601f8de89500860f12. Constitución 1.0.0.

- R1. Un operador puede distinguir resultado de herramienta, observación de campo, persistencia y atribución. Cada afirmación causal exige una operación identificada y un testigo independiente.
- R2. Ejercitar MCP, callback de automatización, acción IA síncrona, cron, campo IA y subagentes en Odoo 20 local. Declarar por familia las fronteras observadas. Las familias pendientes quedan deshabilitadas para atribución.
- R3. Separar intentos que sobreviven al rollback de efectos que sobreviven a la transacción. Probar concurrencia, intervenciones, repetición de valor y recarga de workers.
- R4. Restringir la captura a registros sintéticos inscritos y el acceso por principal, compañía, registro y tipo de evidencia. Excluir credenciales, prompts, argumentos libres y valores del campo del diario. Mantener capturas privadas fuera de Git.
- R5. Medir cobertura y errores contra testigos independientes, latencia y almacenamiento. Mantener la reserva cerrada y los informes de las fases anteriores intactos.

Se admite atribuir únicamente una operación con identidad de escritura observada, marcador confirmado en su misma operación transaccional y continuidad de versión frente al testigo SQL. Un commit de la transacción principal por sí solo resulta insuficiente tras un rollback de savepoint. El alcance experimental inicial es el campo client_order_ref de pedidos sintéticos y una sola herramienta nativa de actualización.
