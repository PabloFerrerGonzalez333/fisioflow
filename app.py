from __future__ import annotations

import json
from pathlib import Path
import streamlit as st

from fisioflow_agents import FisioFlowOrchestrator, IntakeExtractorAgent
from fisioflow_agents.tools import (
    approve_booking,
    get_all_bookings,
    load_json,
    save_triage_booking,
)

# Page Configuration
st.set_page_config(
    page_title="FisioFlow Clinic Command Portal",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load sample cases
sample_cases = load_json("data/sample_cases.json")
sample_names = [case["case_id"] for case in sample_cases]

# Premium Custom CSS Styling (Outfits Google Font, clinic color schemes, card styling)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    .main-header {
        background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
        padding: 2.5rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 2rem;
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.2);
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    .main-header h1 {
        font-weight: 700;
        font-size: 2.5rem;
        margin: 0;
        letter-spacing: -0.5px;
    }
    
    .main-header p {
        font-weight: 300;
        font-size: 1.1rem;
        opacity: 0.9;
        margin-top: 0.5rem;
        margin-bottom: 0;
    }

    .pipeline-container {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #f8fafc;
        padding: 1.5rem;
        border-radius: 12px;
        margin-bottom: 2rem;
        border: 1px solid #e2e8f0;
    }
    
    .pipeline-step {
        display: flex;
        flex-direction: column;
        align-items: center;
        text-align: center;
        flex: 1;
        position: relative;
    }
    
    .pipeline-step:not(:last-child)::after {
        content: '→';
        position: absolute;
        right: -10px;
        top: 25%;
        font-size: 1.5rem;
        color: #94a3b8;
    }
    
    .step-icon {
        width: 48px;
        height: 48px;
        border-radius: 50%;
        background: #e2e8f0;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.2rem;
        font-weight: 600;
        color: #475569;
        margin-bottom: 0.5rem;
        border: 2px solid #cbd5e1;
        transition: all 0.3s ease;
    }
    
    .step-icon.active {
        background: #0d9488;
        color: white;
        border-color: #0f766e;
        box-shadow: 0 0 12px rgba(13, 148, 136, 0.4);
    }
    
    .step-label {
        font-size: 0.85rem;
        font-weight: 500;
        color: #64748b;
    }
    
    .card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        margin-bottom: 1.2rem;
    }
    
    .risk-badge {
        display: inline-block;
        padding: 0.4rem 1rem;
        border-radius: 9999px;
        font-weight: 600;
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    .risk-green {
        background-color: #f0fdf4;
        color: #166534;
        border: 1px solid #bbf7d0;
    }
    
    .risk-amber {
        background-color: #fffbeb;
        color: #92400e;
        border: 1px solid #fde68a;
    }
    
    .risk-red {
        background-color: #fef2f2;
        color: #991b1b;
        border: 1px solid #fecaca;
    }
    
    .agent-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: #0f172a;
        margin-bottom: 0.5rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

# Main Banner Header
st.markdown("""
<div class="main-header">
    <h1>FisioFlow Clinic Portal</h1>
    <p>Enterprise Multi-Agent Safety Screening, Intake Extraction, and Clinical Pathway Router</p>
</div>
""", unsafe_allow_html=True)

# Visual Pipeline Representation
st.markdown("""
<div class="pipeline-container">
    <div class="pipeline-step">
        <div class="step-icon active">1</div>
        <div class="step-label">Intake Extractor</div>
    </div>
    <div class="pipeline-step">
        <div class="step-icon active">2</div>
        <div class="step-label">Privacy Sanitizer</div>
    </div>
    <div class="pipeline-step">
        <div class="step-icon active">3</div>
        <div class="step-label">Safety Gate</div>
    </div>
    <div class="pipeline-step">
        <div class="step-icon active">4</div>
        <div class="step-label">Pathway Router</div>
    </div>
    <div class="pipeline-step">
        <div class="step-icon active">5</div>
        <div class="step-label">Policy Interceptor</div>
    </div>
    <div class="pipeline-step">
        <div class="step-icon active">6</div>
        <div class="step-label">Quality Review</div>
    </div>
</div>
""", unsafe_allow_html=True)

# Session state initialization for extracted values
if "form_age" not in st.session_state:
    st.session_state.form_age = 40
if "form_complaint" not in st.session_state:
    st.session_state.form_complaint = ""
if "form_duration" not in st.session_state:
    st.session_state.form_duration = ""
if "form_symptoms" not in st.session_state:
    st.session_state.form_symptoms = []
if "form_history" not in st.session_state:
    st.session_state.form_history = []
if "form_notes" not in st.session_state:
    st.session_state.form_notes = ""

# Two-Column Portal Layout
col_input, col_workspace = st.columns([1, 1.2])

with col_input:
    st.subheader("📋 Patient Clinical Intake")
    
    # Load Quick Demo case selectors
    st.markdown("##### Quick Demo Presets")
    selected = st.selectbox("Load sample case parameters", ["-- Select a case template --"] + sample_names)
    if selected != "-- Select a case template --":
        case_data = sample_cases[sample_names.index(selected)]
        st.session_state.form_age = int(case_data.get("age", 40)) if case_data.get("age") is not None else 40
        st.session_state.form_complaint = case_data.get("main_complaint", "")
        st.session_state.form_duration = case_data.get("duration", "")
        st.session_state.form_symptoms = case_data.get("symptoms", [])
        st.session_state.form_history = case_data.get("medical_history", [])
        st.session_state.form_notes = case_data.get("notes", "")

    # Tabs for structured input vs unstructured unstructured notes parsing
    tab_unstructured, tab_structured = st.tabs(["✍️ Unstructured Text Parser", "🗂️ Interactive Clinical Form"])
    
    with tab_unstructured:
        st.markdown(
            "<small>Paste clinical logs, WhatsApp triage notes, or dictations. "
            "The AI Extractor Agent will parse it into fields.</small>", 
            unsafe_allow_html=True
        )
        raw_unstructured = st.text_area(
            "Messy clinical intake details",
            placeholder="E.g., Tengo 73 años y me caí ayer. Siento dolor fuerte lumbar y hormigueo en el pie. Historial de osteoporosis...",
            height=200
        )
        if st.button("Run AI Extractor Agent", use_container_width=True):
            with st.spinner("Extracting clinical tokens..."):
                extractor = IntakeExtractorAgent()
                extracted = extractor.extract(raw_unstructured)
                
                st.session_state.form_age = int(extracted.get("age", 40)) if extracted.get("age") is not None else 40
                st.session_state.form_complaint = extracted.get("main_complaint", "")
                st.session_state.form_duration = extracted.get("duration", "")
                st.session_state.form_symptoms = extracted.get("symptoms", [])
                st.session_state.form_history = extracted.get("medical_history", [])
                st.session_state.form_notes = extracted.get("notes", "")
                st.success("Extracted clinical parameters updated in form tab!")

    with tab_structured:
        age_in = st.slider("Patient Age", min_value=1, max_value=120, value=st.session_state.form_age)
        complaint_in = st.text_input("Main complaint / Diagnosis support", value=st.session_state.form_complaint)
        duration_in = st.text_input("Duration of symptoms", value=st.session_state.form_duration)
        
        symptoms_in = st.multiselect(
            "Reported symptoms (select all that apply)",
            options=[
                "localized lumbar pain", "stiffness in the morning", "saddle anesthesia",
                "loss of bladder control", "cervical stiffness", "tension headache",
                "progressive weakness", "foot drop", "loss of strength", "fever", "night sweats"
            ],
            default=[s for s in st.session_state.form_symptoms if s in [
                "localized lumbar pain", "stiffness in the morning", "saddle anesthesia",
                "loss of bladder control", "cervical stiffness", "tension headache",
                "progressive weakness", "foot drop", "loss of strength", "fever", "night sweats"
            ]]
        )
        
        history_in = st.multiselect(
            "Medical History flags",
            options=["no cancer history", "no recent trauma", "osteoporosis", "recent fall"],
            default=[h for h in st.session_state.form_history if h in [
                "no cancer history", "no recent trauma", "osteoporosis", "recent fall"
            ]]
        )
        
        notes_in = st.text_area("Intake Clinician notes / Additional parameters", value=st.session_state.form_notes, height=100)
        ai_consent = st.checkbox("AI-assisted clinical processing consent active", value=True)

    # Trigger Workflow
    run_btn = st.button("🚀 Process Multi-Agent Triage", type="primary", use_container_width=True)

with col_workspace:
    st.subheader("🔬 Triage workspace & AI Output")
    
    if run_btn:
        case_dict = {
            "case_id": "web-portal-intake",
            "age": age_in,
            "main_complaint": complaint_in,
            "duration": duration_in,
            "symptoms": symptoms_in,
            "goals": ["reduce symptoms", "return to activities"],
            "medical_history": history_in,
            "notes": notes_in,
            "consent_for_ai_assist": ai_consent
        }
        
        with st.spinner("Executing agentic workflow playbooks..."):
            # Execute clinical pipeline orchestrator
            result = FisioFlowOrchestrator().run(case_dict)
            
            # Extract risk details
            risk = result["risk_level"]
            case_hash = result["case_hash"]
            approved = result["approved_for_demo"]
            
            # Risk Banner Card
            risk_class = f"risk-{risk}"
            st.markdown(f"""
            <div class="card" style="border-left: 6px solid {'#166534' if risk=='green' else '#92400e' if risk=='amber' else '#991b1b'};">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <h4 style="margin:0; color:#0f172a;">Triage Audit Hash: {case_hash}</h4>
                        <p style="margin:5px 0 0 0; color:#64748b; font-size:0.9rem;">
                            Human-in-the-loop validation status: {'Approved by compliance agent' if approved else 'Requires administrative attention'}
                        </p>
                    </div>
                    <span class="risk-badge {risk_class}">{risk} Risk</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Step by Step Agent timeline cards
            reports_list = result["reports"]
            
            for agent_rep in reports_list:
                a_name = agent_rep["name"]
                a_role = agent_rep["role"]
                a_output = agent_rep["output"]
                a_tools = agent_rep["tools_used"]
                
                with st.expander(f"🤖 {a_name} - {a_role}", expanded=True):
                    if a_tools:
                        st.caption(f"🔧 Tools called: {', '.join(a_tools)}")
                    st.json(a_output)
            
            # Interactive Clinician-in-the-loop overrides & final EHR commitment
            st.subheader("✍️ Clinician Verification Check")
            
            # Extract drafts to show in editable fields
            pathway_output = next(r["output"] for r in reports_list if r["name"] == "Care Pathway Agent")
            admin_output = next(r["output"] for r in reports_list if r["name"] == "Admin Workflow Agent")
            
            final_service = st.selectbox(
                "Verify assigned clinical service routing",
                ["Physiotherapy", "Pelvic floor", "Podiatry", "Nutrition", "Psychology", "Osteopathy"],
                index=["Physiotherapy", "Pelvic floor", "Podiatry", "Nutrition", "Psychology", "Osteopathy"].index(
                    pathway_output.get("routing", {}).get("primary_service", "Physiotherapy")
                )
            )
            
            final_message = st.text_area(
                "Patient message draft edit",
                value=admin_output.get("patient_message_draft", admin_output.get("custom_patient_message", ""))
            )
            
            final_exercises = st.text_area(
                "Assigned Exercise Library prescriptions",
                value=", ".join(pathway_output.get("exercise_draft", {}).get("suggested_exercises", []))
            )
            
            override_notes = st.text_input("Clinician signing notes", placeholder="Add clinical reason for booking override...")
            
            if st.button("💾 Approve & Commit Booking to Clinic EHR SQLite DB", use_container_width=True):
                # Write back finalized clinical record to SQLite
                booking_id = save_triage_booking(
                    case_hash=case_hash,
                    patient_age=age_in,
                    service=final_service,
                    scheduled_at="Assigned schedule slot",
                    notes=f"EHR Clinic Record. Prescriptions: {final_exercises}. Clinician Notes: {override_notes}"
                )
                st.success(f"Finalized record committed to EHR Database! Booking ID assigned: {booking_id}")
                st.rerun()

# --- Section 3: SQLite Triage Booking Records (Clinic Registry Logs) ---
st.markdown("---")
st.subheader("🗃️ SQLite Clinic EHR & Booking Logs Registry")
st.markdown("<small>Audit trail of all triaged bookings saved inside the SQLite database container.</small>", unsafe_allow_html=True)

bookings_list = get_all_bookings()
if bookings_list:
    for book in bookings_list:
        approved_badge = "✅ APPROVED" if book["clinician_approved"] else "⏳ PENDING CLINICIAN SIGNATURE"
        with st.container():
            st.markdown(f"""
            <div class="card" style="background:#f1f5f9; border-left: 4px solid #475569;">
                <div style="display:flex; justify-content: space-between;">
                    <strong>Triage Audit Case: {book['case_hash']}</strong>
                    <span style="font-size:0.85rem; font-weight:600; color:#475569;">{approved_badge}</span>
                </div>
                <div style="font-size:0.9rem; color:#334155; margin-top:8px;">
                    <strong>Service Scheduled:</strong> {book['service']} | 
                    <strong>Patient Age:</strong> {book['patient_age']} | 
                    <strong>EHR Clinical Notes:</strong> {book['notes']}
                </div>
            </div>
            """, unsafe_allow_html=True)
            if not book["clinician_approved"]:
                if st.button(f"Signature Approve Booking #{book['id']}", key=f"app_{book['id']}"):
                    approve_booking(book['id'], "Verified case details and symptoms profile match service criteria.")
                    st.success(f"Signed booking #{book['id']}!")
                    st.rerun()
else:
    st.info("No bookings recorded in the SQLite clinic database registry yet. Run a triage case to record one.")
