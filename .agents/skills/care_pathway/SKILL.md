---
name: care-pathway
description: |
  Routes the patient case to one or more clinic services based on keywords.
  Drafts a first-session clinical plan and lists optional low-risk exercises.
  Blocks routine plan generation if the safety risk level is Red.
  Do NOT prescribe exercises without subsequent clinician validation.
version: 1.0.0
license: MIT
---

# Care Pathway Skill

## When to use
- After the safety risk level has been classified by the Safety Gate.
- To match patient complaints and goals to specific clinic specialties (e.g. Physiotherapy, Pelvic floor, Psychology, Podiatry).
- To draft initial assessment guidelines for the physical therapist.

## When NOT to use
- If the case has NOT been run through the Safety Gate.
- To communicate directly with the patient.

## Workflow
1. Calculate keyword scores for each clinic service matching text tokens.
2. Determine primary and secondary suggested services.
3. If the Safety Gate risk level is **Red**:
   - Do NOT generate exercise recommendations.
   - Set the first-session plan to focus exclusively on urgent medical referral.
4. If the Safety Gate risk level is **Green** or **Amber**:
   - Suggest low-risk educational mobility drills based on symptom region (lumbar, cervical, lower limb, general).
   - Draft a first-session plan focusing on clinical subjective and objective assessment, confirming contraindications, and reviewing accessory factors.
5. Apply LLM post-processing to generate a patient-friendly summary of the care path, reinforcing that final approval belongs to a licensed clinician.
