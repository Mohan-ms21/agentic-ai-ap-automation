
# app_graph.py — LangGraph skeleton orchestrating Nodes and sim agents via crews.py
from __future__ import annotations
from typing import Dict, Any, List, Literal, Callable, Optional
from pydantic import BaseModel
from langgraph.graph import StateGraph, START, END
import time, uuid

from crews import run_agent

class APState(BaseModel):
    invoice_id: str
    config: Dict[str, Any] = {}
    intake: Optional[Dict[str, Any]] = None
    extract: Optional[Dict[str, Any]] = None
    master_data: Optional[Dict[str, Any]] = None
    validation: Optional[Dict[str, Any]] = None
    match: Optional[Dict[str, Any]] = None
    coding: Optional[Dict[str, Any]] = None
    approval: Optional[Dict[str, Any]] = None
    payment: Optional[Dict[str, Any]] = None
    exception: Optional[Dict[str, Any]] = None
    decisions: List[Dict[str, Any]] = []
    route: Literal["ok", "exception", "done"] = "ok"

def decision_card(actor: str, action: str, rationale: str, context: Dict[str, Any] | None = None) -> Dict[str, Any]:
    import uuid, time
    return {
        "id": str(uuid.uuid4()),
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "actor": actor,
        "action": action,
        "rationale": rationale,
        "context": context or {},
    }

SAMPLE_INVOICE = {
    "number": "INV-8843",
    "vendor_name": "TechNova Inc.",
    "currency": "USD",
    "amount": 8400.00,
    "lines": [
        {"sku": "LAP-15", "qty": 10, "unit_price": 800.00, "po": "PO-12345", "gr": True},
        {"sku": "DOCK-1", "qty": 10, "unit_price": 20.00, "po": "PO-12345", "gr": True},
        {"sku": "MOUSE", "qty": 10, "unit_price": 14.00, "po": "PO-12345", "gr": False},
    ],
}
SAMPLE_MDM = {
    "vendors": {"TechNova Inc.": {"id": "V-200145", "risk": "low", "terms": "Net 30"}},
    "po": {"PO-12345": {"lines": {"LAP-15": 800.00, "DOCK-1": 20.00, "MOUSE": 14.00}}},
    "gr": {"PO-12345": {"LAP-15": True, "DOCK-1": True, "MOUSE": False}},
}
POLICY = {"auto_approve_limit": 10000.0, "variance_tolerance_pct": 0.03}

def n1(state: APState, bus=None) -> Dict[str, Any]:
    if bus: bus({"type":"node","name":"N1 Intake & Capture","status":"start"})
    run_agent("Ingestion Pod", "Email Gatekeeper Agent", {"invoice": SAMPLE_INVOICE}, bus)
    run_agent("Ingestion Pod", "OCR/Parse Orchestrator Agent", {"file": "INV-8843.pdf"}, bus)
    intake = {"source": "email", "file": "INV-8843.pdf", "hash": "h123"}
    extract = {"header": {k: SAMPLE_INVOICE[k] for k in ["number","vendor_name","currency","amount"]},
               "lines": SAMPLE_INVOICE["lines"], "confidence": 0.98}
    dc = decision_card("N1.Intake", "normalized", "Invoice captured & normalized.", {"confidence": extract["confidence"]})
    if bus: bus({"type":"node","name":"N1 Intake & Capture","status":"end"})
    return {"intake": intake, "extract": extract, "decisions": state.decisions + [dc]}

def n2(state: APState, bus=None) -> Dict[str, Any]:
    if bus: bus({"type":"node","name":"N2 Understand & Enrich","status":"start"})
    run_agent("Understanding Pod", "Field Extractor LLM Agent", {"extract": state.extract}, bus)
    run_agent("Master Data Pod", "Entity Linker (Vendor) Agent", {"vendor": state.extract["header"]["vendor_name"]}, bus)
    master = {"vendor": SAMPLE_MDM["vendors"]["TechNova Inc."], "po": SAMPLE_MDM["po"], "gr": SAMPLE_MDM["gr"]}
    dc = decision_card("N2.Understand", "enriched", "Linked vendor & pulled PO/GR.")
    if bus: bus({"type":"node","name":"N2 Understand & Enrich","status":"end"})
    return {"master_data": master, "decisions": state.decisions + [dc]}

def n3(state: APState, bus=None) -> Dict[str, Any]:
    if bus: bus({"type":"node","name":"N3 Validate & Risk","status":"start"})
    run_agent("Risk & Compliance Pod", "Duplicate & Near-Duplicate Detector Agent", {"inv": state.extract}, bus)
    run_agent("Risk & Compliance Pod", "Fraud & Anomaly Detector Agent", {"inv": state.extract}, bus)
    validation = {"duplicate": False, "fraud_score": 0.04, "tax_ok": True, "policy_ok": True}
    dc = decision_card("N3.Validate", "validated", "No duplicate, low fraud risk.", {"fraud_score": 0.04})
    if bus: bus({"type":"node","name":"N3 Validate & Risk","status":"end"})
    return {"validation": validation, "decisions": state.decisions + [dc], "route": "ok"}

def n4(state: APState, bus=None) -> Dict[str, Any]:
    if bus: bus({"type":"node","name":"N4 Match & Code","status":"start"})
    simulate_missing_gr = state.config.get("simulate_missing_gr", True)
    lines = state.extract["lines"]
    po = SAMPLE_MDM["po"]["PO-12345"]["lines"]
    missing_gr = any((not ln.get("gr")) for ln in lines)

    run_agent("Matching Pod", "2/3/4-Way Matching Agent", {"lines": lines}, bus)
    run_agent("Matching Pod", "Variance Analyzer Agent", {"lines": lines}, bus)

    if simulate_missing_gr and missing_gr:
        exception = {"type": "MissingGR", "severity": "medium", "details": {"po": "PO-12345", "sku": "MOUSE"}}
        dc = decision_card("N4.Match", "exception_raised", "Missing GR detected; routing to Vendor Care.", {"exception": exception})
        if bus: bus({"type":"node","name":"N4 Match & Code","status":"end"})
        return {"exception": exception, "decisions": state.decisions + [dc], "route": "exception"}

    coding = {"gl": "643500 - Computer Hardware", "cost_center": "IT-Operations", "confidence": 0.94}
    run_agent("Coding Pod", "Auto-GL Coder Agent", coding, bus)
    dc = decision_card("N4.Match", "matched_coded", "3-way match OK; coding proposed.", {"coding": coding})
    if bus: bus({"type":"node","name":"N4 Match & Code","status":"end"})
    return {"coding": coding, "decisions": state.decisions + [dc], "route": "ok"}

def n7(state: APState, bus=None) -> Dict[str, Any]:
    if bus: bus({"type":"node","name":"N7 Vendor Care & Disputes","status":"start"})
    ex = state.exception or {}
    if ex.get("type") == "MissingGR":
        run_agent("Exceptions/Comms Pod", "Vendor Communications/Dispute Resolver Agent",
                  {"to": "buyer@customer.com", "subject": "Please confirm GR"}, bus)
        mdm = state.master_data.copy()
        mdm["gr"]["PO-12345"]["MOUSE"] = True
        dc = decision_card("N7.Vendor", "autofix_applied", "GR received; resuming flow.", {"exception_was": ex})
        if bus: bus({"type":"node","name":"N7 Vendor Care & Disputes","status":"end"})
        return {"master_data": mdm, "exception": None, "decisions": state.decisions + [dc], "route": "ok"}
    dc = decision_card("N7.Vendor", "manual_required", "Unable to auto-resolve.", {"exception": ex})
    if bus: bus({"type":"node","name":"N7 Vendor Care & Disputes","status":"end"})
    return {"decisions": state.decisions + [dc], "route": "exception"}

def n5(state: APState, bus=None) -> Dict[str, Any]:
    if bus: bus({"type":"node","name":"N5 Decide & Approve","status":"start"})
    amount = state.extract["header"]["amount"]
    agent_mode = state.config.get("agent_mode", True)
    within_limit = amount <= POLICY["auto_approve_limit"]
    result = {"approved": False, "delegate": None}
    if agent_mode and within_limit:
        result = {"approved": True, "delegate": state.config.get("approver", "john.doe")}
        dc = decision_card("N5.Approve", "approved_delegated", f"Agent Mode approved for {result['delegate']}.", {"amount": amount})
    else:
        dc = decision_card("N5.Approve", "awaiting_human", "Requires human approval.", {"amount": amount})
    if bus: bus({"type":"node","name":"N5 Decide & Approve","status":"end"})
    return {"approval": result, "decisions": state.decisions + [dc], "route": "ok" if result["approved"] else "exception"}

def n6(state: APState, bus=None) -> Dict[str, Any]:
    if bus: bus({"type":"node","name":"N6 Pay & Reconcile","status":"start"})
    payment = {"ready": True, "method": "ACH", "status": "Paid", "reference": "ACH-2025-10041382"}
    dc = decision_card("N6.Pay", "paid", "Payment executed & reconciled.", payment)
    if bus: bus({"type":"node","name":"N6 Pay & Reconcile","status":"end"})
    return {"payment": payment, "decisions": state.decisions + [dc], "route": "ok"}

def n8(state: APState, bus=None) -> Dict[str, Any]:
    if bus: bus({"type":"node","name":"N8 Governance & Learning","status":"start"})
    kpis = {"touchless": bool(state.approval and state.approval.get("approved")),
            "cycle_time_sec_est": 6, "exceptions_encountered": 1 if state.exception else 0}
    dc = decision_card("N8.Gov", "finalized", "KPIs emitted & audit sealed.", kpis)
    if bus: bus({"type":"node","name":"N8 Governance & Learning","status":"end"})
    return {"decisions": state.decisions + [dc], "route": "done"}

def run_flow(config: Dict[str, Any], bus=None) -> APState:
    state = APState(invoice_id=SAMPLE_INVOICE["number"], config=config)

    for fn in [n1, n2, n3, n4]:
        upd = fn(state, bus); state = state.model_copy(update=upd)
        if state.route == "exception":
            upd = n7(state, bus); state = state.model_copy(update=upd)
            upd = n4(state, bus); state = state.model_copy(update=upd)

    upd = n5(state, bus); state = state.model_copy(update=upd)
    if state.route == "exception":
        upd = n7(state, bus); state = state.model_copy(update=upd)
        upd = n5(state, bus); state = state.model_copy(update=upd)

    upd = n6(state, bus); state = state.model_copy(update=upd)
    upd = n8(state, bus); state = state.model_copy(update=upd)
    return state
