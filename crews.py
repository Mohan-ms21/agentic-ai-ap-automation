
# crews.py — Pods & Agents catalog (sim) + event bus helpers

from typing import List, Dict, Any, Callable

# Pods -> Agents list (44 total)
PODS: Dict[str, List[str]] = {
    # N1 Intake & Capture
    "Ingestion Pod": [
        "Email Gatekeeper Agent",
        "Inbound Classifier Agent",
        "OCR/Parse Orchestrator Agent",
        "EDI/XML/PEPPOL Normalizer Agent",
        "Priority Router Agent",
    ],
    # N2 Understand & Enrich
    "Understanding Pod": [
        "Field Extractor LLM Agent",
        "Layout Resolver Agent",
        "Confidence Scoring Agent",
    ],
    "Master Data Pod": [
        "Entity Linker (Vendor) Agent",
        "ERP Data Fetcher (MCP) Agent",
        "MDM Sync Agent",
    ],
    "Knowledge/FX Pod": [
        "RAG Retrieval Agent",
        "Currency & FX Enricher Agent",
    ],
    # N3 Validate & Risk
    "Risk & Compliance Pod": [
        "Schema Validator Agent",
        "Data Normalizer Agent",
        "PII Redactor Agent",
        "Duplicate & Near-Duplicate Detector Agent",
        "Fraud & Anomaly Detector Agent",
        "Policy & Threshold Guardrails Agent",
        "Tax Determination Agent",
    ],
    # N4 Match & Code
    "Matching Pod": [
        "2/3/4-Way Matching Agent",
        "Variance Analyzer Agent",
        "Tolerance Tuner Agent",
        "Freight/Extras Allocator Agent",
    ],
    "Coding Pod": [
        "Auto-GL Coder Agent",
        "Cost Object Recommender Agent",
        "Accruals Recommender Agent",
    ],
    # N5 Decide & Approve
    "Approval Pod": [
        "Approval Path Planner Agent",
        "Auto-Approval Executor Agent",
        "Approver Copilot Agent (HITL)",
    ],
    # N6 Pay & Reconcile
    "Payments Pod": [
        "Payment Readiness Checker Agent",
        "Payment Method Optimizer Agent",
        "Payment Initiation Orchestrator Agent",
    ],
    "Close/Reconciliation Pod": [
        "Remittance & Reconciliation Agent",
        "Statement Match Agent",
    ],
    # N7 Vendor Care & Disputes
    "Exceptions/Comms Pod": [
        "Exception Root-Cause + Fixer Agent",
        "Case Router Agent",
        "Vendor Communications/Dispute Resolver Agent",
    ],
    # N8 Governance & Learning
    "Platform/Governance Pod": [
        "Planner/Orchestrator Agent",
        "Prompt & Context Curator Agent",
        "MCP Connector Manager Agent",
        "Telemetry & Explainability Agent",
        "KPI & Value Realization Agent",
        "Model Governance & Experimentation Agent",
    ],
}

def list_all_agents() -> Dict[str, list]:
    return PODS

def run_agent(pod: str, agent: str, payload: Dict[str, Any], bus: Callable[[Dict[str, Any]], None]):
    """
    Simulates running an agent. Replace with real CrewAI SDK/Cloud calls later.
    """
    if bus:
        bus({"type": "agent_run", "pod": pod, "agent": agent, "status": "started"})
    # Sim outputs based on agent role
    out = {"ok": True}
    if "Duplicate" in agent:
        out = {"duplicate": False, "similarity": 0.12}
    elif "Fraud" in agent:
        out = {"fraud_score": 0.04}
    elif "Tax Determination" in agent:
        out = {"tax_ok": True, "rate": 0.0}
    elif "Matching Agent" in agent or "3/4-Way" in agent:
        out = {"matched": True}
    elif "Vendor Communications" in agent:
        out = {"email_subject": "Request for GR confirmation", "status": "sent"}
    elif "Auto-GL Coder" in agent:
        out = {"gl": "643500 - Computer Hardware", "confidence": 0.94}
    if bus:
        bus({"type": "agent_run", "pod": pod, "agent": agent, "status": "completed"})
    return out
