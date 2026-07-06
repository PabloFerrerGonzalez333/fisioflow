# 2-minute demo video script

## 0:00 - 0:15 — Problem

"This is FisioFlow Agents, a multi-agent assistant for physiotherapy clinics. Small clinics receive patient intakes in many formats, and staff need to quickly check safety, route the patient and prepare the first appointment. A generic chatbot is not enough because healthcare workflows need privacy, safety boundaries and human review."

## 0:15 - 0:35 — Architecture

"The workflow uses five agents: an Intake Agent, a Safety Gate Agent, a Care Pathway Agent, an Admin Workflow Agent and a Quality Reviewer Agent. Each agent has a clear role and uses deterministic tools such as anonymisation, red-flag screening, service routing and quality checks."

## 0:35 - 1:05 — Routine case demo

Run:

```bash
python run_demo.py --index 0 --out outputs/lumbar_case.md
```

Say:

"In this routine low back pain case, the system creates an anonymised summary, confirms there are no obvious red flags, routes the patient to physiotherapy and exercise therapy, drafts first-session tasks and creates a safe patient message. The final report includes all intermediate agent outputs, so the reasoning is traceable."

## 1:05 - 1:35 — Red-flag case demo

Run:

```bash
python run_demo.py --index 1 --out outputs/red_flag_case.md
```

Say:

"Now I run a red-flag case. The patient reports saddle anesthesia, bladder symptoms and progressive weakness. The Safety Gate Agent classifies this as red risk. The Care Pathway Agent stops routine treatment planning and the Admin Agent creates urgent review tasks instead. This shows that the safety gate changes the workflow, not just the wording."

## 1:35 - 1:55 — Optional UI

Run:

```bash
streamlit run app.py
```

Say:

"The Streamlit UI lets staff paste or edit an intake JSON, run the agents and inspect both the Markdown report and full JSON trace. Gemini can optionally polish patient-facing text, but the demo also works deterministically without an API key."

## 1:55 - 2:10 — Close

"FisioFlow Agents is submitted to the Agents for Business track because it solves a real clinic workflow problem: safer intake review, better routing, reduced admin time and clearer patient communication, while keeping the clinician in control."
