# FisioFlow Agents: Safe AI Intake and Workflow Assistant for Physiotherapy Clinics

## Project overview

FisioFlow Agents is a multi-agent prototype for physiotherapy and health clinics. It converts a patient intake into an anonymised summary, screens for safety red flags, routes the patient to the most relevant service, drafts clinic tasks and patient communication, and then performs a final quality review.

I selected the **Agents for Business** track because the project solves a real operational problem for small clinics: turning unstructured patient intake into a safe and consistent workflow. The business value is reduced admin time, better triage consistency, improved patient communication and clearer handover between services.

The project is intentionally scoped as a clinician-support tool. It does not diagnose, prescribe treatment autonomously or replace professional judgement.

## Problem

Small multidisciplinary clinics receive patient information through forms, WhatsApp messages, calls and notes. Before the first appointment, staff often need to answer the same questions:

- Is there any red flag that should stop routine physiotherapy booking?
- Which service should review the case first?
- What information is missing?
- What should the patient be told before the visit?
- How can we document the reasoning safely and consistently?

Manual handling is slow and inconsistent. A generic chatbot is risky because it may overstep into diagnosis or ignore privacy boundaries. FisioFlow Agents addresses this by using a specialised, traceable multi-agent workflow.

## Solution

The workflow receives a structured patient intake JSON and passes it through five agents:

1. **Intake Agent**: anonymises the intake, creates a case hash and identifies missing information.
2. **Safety Gate Agent**: screens for red flags such as saddle anesthesia, bladder/bowel symptoms, severe trauma, infection signs, cardiopulmonary symptoms or progressive neurological deficits.
3. **Care Pathway Agent**: routes the case to the right service and drafts a first-session plan. If risk is red, it blocks routine care planning.
4. **Admin Workflow Agent**: creates internal tasks and a safe patient message draft.
5. **Quality Reviewer Agent**: checks for privacy, safety boundaries and banned unsafe claims.

The result is a Markdown report and a JSON trace that can be reviewed by a human clinician.

## Technical implementation

The prototype is implemented in Python with a deterministic fallback so it can run in a Kaggle notebook or local environment even without API credentials. It also supports optional Gemini text generation through `GOOGLE_API_KEY` or `GEMINI_API_KEY`.

Main components:

- `fisioflow_agents/models.py`: dataclasses for patient cases and agent reports.
- `fisioflow_agents/tools.py`: callable tools for anonymisation, safety screening, service routing and exercise selection.
- `fisioflow_agents/agents.py`: five specialised agents with explicit roles.
- `fisioflow_agents/orchestrator.py`: sequential workflow, trace capture and lightweight memory.
- `app.py`: Streamlit demo UI.
- `run_demo.py`: CLI demo runner.
- `tests/test_safety.py`: tests for red-flag detection, routing and privacy masking.

## Agent design choices

### 1. Safety-first orchestration

The Safety Gate Agent runs before the care-planning agent. If the case is red risk, the Care Pathway Agent does not produce a normal treatment plan and instead recommends urgent medical evaluation according to clinic protocol.

### 2. Tool-using agents

The agents do not rely only on a large prompt. They call deterministic tools for safety, privacy and routing. This makes the output more auditable and easier to test.

### 3. Human-in-the-loop boundary

Every generated plan is framed as a draft for clinician review. This is essential in healthcare-adjacent workflows.

### 4. Traceability

Every agent returns a structured `AgentReport` with role, output and tools used. The final report includes all intermediate outputs, making it easy to understand why the workflow made a recommendation.

### 5. Privacy by default

The Intake Agent masks contact details and stores only a case hash in memory.

## Evaluation

The prototype includes three initial tests:

- Red-flag terms trigger a red risk level.
- Unclear cases default to physiotherapy routing instead of failing.
- Email and phone data are masked.

Manual evaluation can be done by running the three sample cases:

- Normal lumbar case: should route to physiotherapy/exercise and produce a first-session workflow.
- Red-flag case: should stop routine planning and escalate.
- Neck stiffness case: should route to physiotherapy and possibly psychology/exercise due to stress and sleep notes.

## Demo script

The demo shows two contrasting cases:

1. A routine low back pain case where the agents produce an intake summary, routing, tasks and a patient message.
2. A red-flag case where the Safety Gate Agent changes the entire workflow and blocks routine treatment planning.

This demonstrates that the project is not just a chatbot; it is an agentic workflow with tools, memory, safety gates and review.

## Business impact

For a small clinic, this type of agent could:

- reduce pre-visit admin work,
- standardise intake review,
- improve patient communication,
- support multidisciplinary routing,
- reduce the chance of missing obvious safety signals,
- create consistent handover notes for clinicians.

## Limitations and future work

This is a capstone prototype. A production system would need:

- validated clinical rules reviewed by licensed professionals,
- integration with the clinic's booking and EHR systems,
- GDPR-compliant storage and consent management,
- role-based access control,
- audit logs,
- continuous monitoring,
- multilingual patient communication,
- more robust evaluation against real anonymised cases.

## Conclusion

FisioFlow Agents demonstrates a practical business use case for AI agents in a healthcare-adjacent environment. The project combines multi-agent orchestration, tool use, memory, privacy controls, safety gating and human review to solve a real clinic workflow problem.
