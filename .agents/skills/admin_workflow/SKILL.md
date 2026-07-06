---
name: admin-workflow
description: |
  Generates administrative clinic checklists, internal booking tasks, and patient portal drafts.
  Adapts messaging tone and booking slots depending on the safety screening results.
  Do NOT bypass clinician approval before sending outward patient messages.
version: 1.0.0
license: MIT
---

# Admin Workflow Skill

## When to use
- Once the care pathway and safety risk have been calculated.
- To produce clinical and administrative checklist items.
- To draft patient-facing email or portal messages summarizing the next steps.

## When NOT to use
- To decide the clinical care pathway or treatment.
- To perform safety screening.

## Workflow
1. Read the Safety Gate risk level:
   - If **Red**:
     - Create internal high-priority alerts to flag the case for immediate review.
     - Block routine bookings.
     - Draft a patient message advising urgent medical attention.
   - If **Green** or **Amber**:
     - Suggest booking a routine evaluation slot matching the primary care pathway service.
     - Create clinical preparation tasks (outcome measures, gathering missing info).
     - Draft a patient message confirming receipt and highlighting clinician review.
2. Verify available practitioner slots from the database context and append booking instructions to the admin checklist.
