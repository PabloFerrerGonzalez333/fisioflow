from __future__ import annotations

import json

import streamlit as st

from fisioflow_agents import FisioFlowOrchestrator
from fisioflow_agents.tools import load_json

st.set_page_config(page_title="FisioFlow Agents", page_icon="🧠", layout="wide")
st.title("FisioFlow Agents")
st.caption("Multi-agent intake, safety screening and workflow support for physiotherapy clinics.")

sample_cases = load_json("data/sample_cases.json")
sample_names = [case["case_id"] for case in sample_cases]
selected = st.selectbox("Choose a demo case", sample_names)
default_case = sample_cases[sample_names.index(selected)]

raw = st.text_area("Patient intake JSON", value=json.dumps(default_case, indent=2), height=320)

if st.button("Run agents"):
    try:
        case = json.loads(raw)
        result = FisioFlowOrchestrator().run(case)
        st.subheader("Summary")
        st.json({
            "case_hash": result["case_hash"],
            "risk_level": result["risk_level"],
            "approved_for_demo": result["approved_for_demo"],
        })
        st.subheader("Agent report")
        st.markdown(result["markdown_report"])
        with st.expander("Full trace JSON"):
            st.json(result)
    except Exception as exc:
        st.error(f"Could not run workflow: {exc}")
