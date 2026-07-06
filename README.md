# FisioFlow Agents

**Track:** Agents for Business  
**Theme:** AI-assisted intake, safety screening and workflow automation for physiotherapy clinics.

FisioFlow Agents is a small multi-agent prototype that helps a physiotherapy clinic turn a patient intake into a safe, traceable and useful workflow:

1. anonymise and summarise the intake,
2. screen for red flags before routine physiotherapy planning,
3. route the patient to the right clinic service,
4. draft first-session tasks and patient communication,
5. run a final quality/safety review.

The project is designed as a capstone-sized demo, not a medical device. It does **not** diagnose, prescribe treatment autonomously, or replace clinician judgement.

## Why this matters

Small health and wellness clinics often lose time converting unstructured intake notes into actionable plans. The risk is not only inefficiency; it is also missing safety signals, sending inconsistent patient messages, or routing patients to the wrong service. FisioFlow Agents demonstrates how a clinic could use agentic AI to support operations while keeping human review and safety boundaries explicit.

## Agent architecture

```text
Patient Intake JSON
      |
      v
[Intake Agent] -> anonymised summary + missing info
      |
      v
[Safety Gate Agent] -> red/amber/green risk screening
      |
      v
[Care Pathway Agent] -> service routing + draft plan + exercise suggestions
      |
      v
[Admin Workflow Agent] -> clinic tasks + patient message draft
      |
      v
[Quality Reviewer Agent] -> privacy/safety/usefulness checks
```

## Features

- Multi-agent workflow with explicit roles.
- Tool use: privacy scrubber, red-flag screen, service router, exercise selector, quality checks.
- Lightweight memory: stores anonymised case hash, risk level and approval status in `.memory/session_history.jsonl`.
- Optional Gemini polishing through `GOOGLE_API_KEY` or `GEMINI_API_KEY`.
- Deterministic fallback so the demo runs even without an API key.
- Streamlit UI for a quick video demo.
- Tests for safety, routing and privacy masking.

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run_demo.py --index 0 --out outputs/report.md
```

Optional Streamlit UI:

```bash
streamlit run app.py
```

Optional Gemini:

```bash
export GOOGLE_API_KEY="your_key_here"
python run_demo.py --index 0
```

## Demo cases

`data/sample_cases.json` includes:

- `demo-lbp-001`: low back pain after training volume increase.
- `demo-redflag-002`: red-flag case with saddle anesthesia and bladder symptoms.
- `demo-neck-003`: neck stiffness/headache linked to long workdays and stress.

## Example commands for the video

```bash
python run_demo.py --index 0 --out outputs/lumbar_case.md
python run_demo.py --index 1 --out outputs/red_flag_case.md
streamlit run app.py
```

In the demo, show how the red-flag case changes the workflow: the system stops routine treatment planning and escalates to medical review.

## Safety and privacy design

- Direct identifiers such as email, phone and ID-like strings are masked before model use.
- The report uses a case hash instead of a patient name.
- The safety agent blocks routine care planning when red flags are detected.
- A reviewer agent checks for unsafe claims.
- All clinical outputs are labelled as clinician-reviewed drafts.

## Limitations

- Red-flag detection is rule-based and intentionally conservative.
- The exercise library is small and educational.
- This is a prototype for workflow support, not clinical decision automation.
- A production version would require validated clinical protocols, audit logs, role-based access, GDPR controls, monitoring and formal evaluation.

## Suggested Kaggle submission title

**FisioFlow Agents: Safe AI Intake and Workflow Assistant for Physiotherapy Clinics**
