# Antecedentes técnicos de INV-00.11.04

| Línea | Antecedente | Aplicación al estudio |
|---|---|---|
| Respuestas con citas | ALCE separa corrección, calidad de citas y fluidez en una evaluación de respuestas generadas. | Distinguir valor correcto, cita existente y sustento completo. [Gao et al., EMNLP 2023](https://aclanthology.org/2023.emnlp-main.398/) |
| Pruebas que acompañan respuestas | Proof-Carrying Answers propone evidencias verificables y recibos criptográficos asociados a afirmaciones. | Distinguir la trazabilidad verificable de la evaluación del significado de un hecho empresarial. [Proof-Carrying Answers, ACSAC Workshops](https://www.computer.org/csdl/proceedings-article/acsac-workshops/2025/453600a405/2eOZTkNoHSM) |
| Grafos de evidencia | Document Graph Networks representa texto como un grafo para identificar hechos de apoyo en preguntas de varios pasos. | Comparar representación con fuentes fijas antes de atribuir un efecto a la expansión del grafo. [Thayaparan et al., TextGraphs 2019](https://aclanthology.org/D19-5306/) |
| Procedencia | PROV-DM distingue entidades, actividades y agentes y define relaciones de procedencia. | Conservar el vínculo entre afirmación, fuente versionada y ejecución que produce la evidencia. [Recomendación W3C PROV-DM](https://www.w3.org/TR/prov-dm/) |
| Argumentación | El marco de Dung estudia la aceptabilidad al modelar ataques entre argumentos. | Conservar evidencias rivales vigentes para evitar resolver conflictos por simple orden de aparición. La comprobación de este ensayo queda limitada a reglas explícitas de alcance y oposición. [Dung, Artificial Intelligence 1995](https://www.sciencedirect.com/science/article/pii/000437029400041X) |
| Pruebas y recuperación de varios pasos | HotpotQA anota hechos de apoyo. ProofWriter estudia implicaciones y pruebas derivadas de reglas expresadas en lenguaje natural. | Evaluar el conjunto de premisas por separado del valor final y de la cobertura de candidatos. [Yang et al., EMNLP 2018](https://aclanthology.org/D18-1259/), [Tafjord et al., Findings ACL 2021](https://aclanthology.org/2021.findings-acl.317/) |
| Verificación de afirmaciones | FEVER distingue afirmaciones sustentadas, refutadas y con información insuficiente, con conjuntos de evidencia para los casos decidibles. | Separar refutación, falta de evidencia y conflicto de fuentes aplicables al mismo alcance. [Thorne et al., NAACL 2018](https://aclanthology.org/N18-1074/) |

La hipótesis específica de Odoograph es el valor de componer evidencia
de una operación de ERP con su versión, identidad, compañía, permiso,
condición y efecto. El ensayo usa esos antecedentes como diseño
experimental y deja abierta la generalización al funcionamiento de Odoo.
