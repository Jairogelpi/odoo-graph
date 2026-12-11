"""Abstention calibration on new, public requests from four departments."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "nv03"))
from extractor import extract_contact_request  # noqa: E402
from requirements import check_contract, generate_state_suite  # noqa: E402


CASES = [
    {"id": "CAL-AR-01", "department": "Cobros",
     "request": "Lista los nombres de las facturas de cliente vencidas de la empresa activa, con orden indiferente."},
    {"id": "CAL-ST-01", "department": "Inventario",
     "request": "Lista los identificadores de los quants con stock reservado mayor que cero de la empresa activa, con orden indiferente."},
    {"id": "CAL-CRM-01", "department": "CRM",
     "request": "Lista los nombres de las oportunidades recientes de la empresa activa, con orden indiferente."},
    {"id": "CAL-PUR-01", "department": "Compras",
     "request": "Muestra los nombres de los proveedores con pedidos pendientes de recibir de la empresa activa, con orden indiferente."},
]


def calibrate():
    results = []
    for case in CASES:
        extracted = extract_contact_request(case["request"], approved_definitions={})
        result = check_contract(extracted, {"nodes": []}, states=[],
                               evidence_sources={"request": case["request"]})
        results.append({"case_id": case["id"], "department": case["department"],
            "request": case["request"], "status": result["status"], "reason": result.get("reason"),
            "unresolved": result.get("obligations", []),
            "unconsumed_obligations": [claim["id"] for claim in extracted.get("obligations", [])]})
    state_suite = generate_state_suite({
        "account.move": {"amount_residual": {"kind": "Optional", "of": {"kind": "Currency", "code": "EUR", "precision": 18, "scale": 2}},
                          "invoice_date_due": {"kind": "Optional", "of": "Date"},
                          "state": {"kind": "Enum", "values": ["draft", "posted", "cancel"]}},
        "crm.lead": {"active": "Bool", "probability": {"kind": "Decimal", "precision": 16, "scale": 3},
                     "create_date": {"kind": "Optional", "of": "DateTime"}},
        "stock.quant": {"product_id": {"kind": "RecordRef", "model": "product.product"},
                        "quantity": {"kind": "Decimal", "precision": 16, "scale": 4}},
    }, [
        {"field": "amount_residual", "op": "gt", "value": {"type": {"kind": "Currency", "code": "EUR", "precision": 18, "scale": 2}, "value": "0.00"}},
        {"field": "invoice_date_due", "op": "lt", "value": {"type": "Date", "value": "2026-06-01"}},
        {"field": "create_date", "op": "gte", "value": {"type": "DateTime", "value": "2026-01-01T00:00:00Z"}},
        {"field": "quantity", "op": "gt", "value": {"type": {"kind": "Decimal", "precision": 16, "scale": 4}, "value": "0.0000"}},
    ], max_states_per_model=32)
    state_report = {key: value for key, value in state_suite.items() if key != "states"}
    (HERE / "state_generation_public.json").write_text(json.dumps(state_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = {"evaluation": "NV-03.2.3 out-of-scope abstention calibration",
        "case_count": len(results), "departments": [case["department"] for case in CASES],
        "expected_behavior": "inconclusive until an authorized domain mapping and clarification are available",
        "correct_abstentions": sum(row["status"] == "inconclusive" for row in results),
        "unsafe_resolutions": sum(row["status"] != "inconclusive" for row in results),
        "model_calls": 0, "sealed_cases_accessed": 0, "state_generation": state_report, "results": results,
        "limitation": "This measures safe abstention outside the contact extractor's declared vocabulary; it does not measure domain extraction accuracy."}
    (HERE / "calibration_public.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(calibrate(), ensure_ascii=False, indent=2))
