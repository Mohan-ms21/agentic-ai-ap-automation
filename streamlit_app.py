
# streamlit_app.py — Visual demo for Agentic AI AP
import streamlit as st
import json, time
from app_graph import run_flow, APState
from crews import list_all_agents

st.set_page_config(page_title="Agentic AI AP — Demo", layout="wide")

st.title("🧠 Agentic AI AP — Autonomous Invoice Processing")
st.caption("LangGraph (orchestration) + Agents (sim), audit trail & KPIs")

with st.sidebar:
    st.header("Scenario Controls")
    agent_mode = st.toggle("Agent Mode (delegated approval)", value=True)
    simulate_missing_gr = st.toggle("Simulate Missing GR Exception", value=True)
    approver = st.text_input("Approver User", value="john.doe")
    run_btn = st.button("🚀 Run Demo")

col1, col2 = st.columns([1.15, 1])

with col1:
    st.subheader("Flow & Activity")
    node_status = st.empty()
    progress = st.progress(0)
    st.markdown("**Agent Activity**")
    activity = st.empty()

with col2:
    st.subheader("Invoice & Outputs")
    inv_box = st.empty()
    audit_exp = st.expander("Audit Trail (DecisionCards)")
    kpi_box = st.empty()
    st.subheader("Pods & Agents")
    pods = list_all_agents()
    for pod, agents in pods.items():
        st.markdown(f"- **{pod}**: {', '.join(agents)}")

def bus(evt):
    if evt.get("type") == "node":
        if evt["status"] == "start":
            node_status.info(f"▶️ Entering **{evt['name']}**")
        else:
            node_status.success(f"✅ Completed **{evt['name']}**")
    elif evt.get("type") == "agent_run":
        prev = activity.container()
        with prev:
            st.write(f"- {evt.get('pod')} → **{evt.get('agent')}** — {evt.get('status')}")

if run_btn:
    activity.write("")
    node_status.info("Starting...")
    progress.progress(5)

    config = {"agent_mode": agent_mode, "simulate_missing_gr": simulate_missing_gr, "approver": approver}
    state: APState = run_flow(config, bus)

    for p in [25, 45, 65, 85, 100]:
        time.sleep(0.1)
        progress.progress(p)

    inv = state.extract["header"] if state.extract else {}
    with inv_box:
        st.markdown(f"**Invoice:** {inv.get('number','-')}  \n"
                    f"**Vendor:** {inv.get('vendor_name','-')}  \n"
                    f"**Amount:** {inv.get('amount','-')} {inv.get('currency','')}  \n"
                    f"**Approval:** {state.approval}  \n"
                    f"**Payment:** {state.payment}")

    with audit_exp:
        st.json(state.decisions)

    final = state.decisions[-1] if state.decisions else {}
    kpis = final.get("context", {})
    with kpi_box:
        colA, colB, colC = st.columns(3)
        colA.metric("Touchless", "Yes" if kpis.get("touchless") else "No")
        colB.metric("Cycle Time (sec)", kpis.get("cycle_time_sec_est", "-"))
        colC.metric("Exceptions", kpis.get("exceptions_encountered", "-"))

    st.success("Run complete ✅")
