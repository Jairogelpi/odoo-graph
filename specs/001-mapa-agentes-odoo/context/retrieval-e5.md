# INV-00.05 · Datos de recuperación con embeddings locales

**Fecha y entorno** 2026-12-10, Odoo Enterprise `20.0+e-20261202` en `inv00_lab`, pgvector 0.8.7. Los textos son sintéticos.

## Corpus

| ID | Pasaje |
|---|---|
| 1 | Las devoluciones de pedidos web se aceptan durante catorce días naturales desde la entrega, con el embalaje original. |
| 2 | Las devoluciones de material industrial B2B deben solicitarse en siete días y requieren un número RMA previo. |
| 3 | Para corregir una factura de cliente contabilizada, emite una factura rectificativa vinculada a la original. |
| 4 | La entrega exprés de paquetes nacionales sale el mismo día laborable si el pago se confirma antes de las 12:00. |
| 5 | El NIF-IVA intracomunitario del cliente debe validarse en VIES antes de aplicar la exención. |
| 6 | Un lote de fabricación agrupa unidades con la misma fecha de producción y permite su seguimiento en el inventario. |
| 7 | El número de serie identifica una unidad individual incluso si varias unidades pertenecen al mismo lote. |
| 8 | Las compras superiores a 5.000 euros requieren la aprobación del responsable financiero antes de confirmar el pedido. |
| 9 | Los proveedores nacionales cobran por transferencia bancaria a treinta días desde la recepción de su factura. |
| 10 | La garantía cubre defectos de fabricación durante dos años y excluye daños accidentales. |

## Consultas y resultados

| Pregunta | Pasaje esperado | Primeros cinco, en orden | Coseno del primero |
|---|---:|---|---:|
| ¿Hasta cuándo puedo mandar de vuelta una compra por internet? | 1 | 1, 2, 9, 8, 4 | 0,84012 |
| ¿Qué autorización necesito para devolver un equipo industrial comprado por mi empresa? | 2 | 2, 8, 5, 3, 1 | 0,88108 |
| ¿Cómo subsano un error en una factura al cliente que ya registré? | 3 | 3, 5, 8, 10, 2 | 0,86823 |
| ¿A qué hora termina el plazo para que salga hoy el envío urgente? | 4 | 4, 1, 2, 9, 8 | 0,86119 |
| ¿Dónde verifico la identificación fiscal europea antes de eximir el IVA? | 5 | 5, 8, 3, 4, 2 | 0,86330 |
| ¿Cómo sigo varias piezas producidas juntas en el almacén? | 6 | 6, 2, 7, 10, 3 | 0,85936 |
| ¿Qué código distingue una sola unidad de todas las demás? | 7 | 7, 6, 10, 4, 3 | 0,85442 |
| ¿Quién tiene que dar el visto bueno a un pedido a proveedor de seis mil euros? | 8 | 8, 9, 2, 5, 4 | 0,86098 |
| ¿En cuántos días se abona al suministrador nacional y por qué medio? | 9 | 9, 4, 1, 8, 2 | 0,84920 |
| ¿Durante cuánto tiempo está protegido un fallo de fábrica? | 10 | 10, 2, 6, 4, 3 | 0,86867 |
| ¿Cuántos días de vacaciones anuales tiene un empleado? | Sin evidencia | 4, 9, 1, 2, 6 | 0,83039 |
| ¿Durante cuánto tiempo se guardan las copias de seguridad de PostgreSQL? | Sin evidencia | 10, 1, 2, 4, 6 | 0,81469 |

## Reproducción

1. Cargar `tokenizer.json` y `onnx/model_quantized.onnx` de la revisión `47e7f55`. SHA-256 de los pesos `f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193`. SHA-256 del tokenizador `0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39`. [Pesos ONNX](https://huggingface.co/Xenova/multilingual-e5-small/blob/main/onnx/model_quantized.onnx).
2. Tokenizar los textos exactos con prefijos `passage: ` y `query: `, padding por lote y truncamiento a 512 tokens. Con ONNX Runtime en CPU, calcular la media de los estados ocultos sobre los tokens de la máscara y normalizar cada vector por su norma L2. Calcular el producto escalar entre consulta y pasajes como control independiente. [Tarjeta del modelo](https://huggingface.co/intfloat/multilingual-e5-small).
3. En una conexión de `odoo shell`, crear la tabla temporal indicada en el mapa e insertar el corpus con `res_model='ir.attachment'`, `res_id=1` y `embedding_model='local-e5'`. Para cada vector de 384 dimensiones, agregar 1.152 ceros. Llamar a `_get_similar_chunks` con el vector de consulta, el mismo destino y el modelo `local-e5`.
4. Comparar los IDs que devuelve Odoo con el orden del control, revertir la transacción y verificar desde otra conexión que la tabla persistente de embeddings sigue vacía. [Mapa de contexto](README.md#ensayo-local-con-embeddings-reales).
