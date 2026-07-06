---
name: safety-gate
description: |
  Screens the patient intake for critical red flags and signs of urgent medical conditions.
  Classifies cases into Red, Amber, or Green risk levels.
  Do NOT use for diagnosing pathologies or prescribing routine care.
version: 1.0.0
license: MIT
---

# Safety Gate Skill

## When to use
- Right after patient intake details have been collected and summarized.
- Before any exercises are suggested or routine appointments are booked.
- To detect symptoms pointing to urgent medical emergencies (e.g., cauda equina, fractures, cardiopulmonary conditions, progressive neurological loss).

## When NOT to use
- To summarize patient details.
- To schedule or confirm routine clinical slots.

## Workflow
1. Combine all intake text chunks (complaint, duration, symptoms, notes).
2. Scan for red flag keywords/phrases (e.g., "saddle anesthesia", "loss of bladder control", "progressive weakness", "chest pain").
3. Apply negation logic to check if these terms were negated (e.g., "no leg numbness").
4. Classify risk level:
   - **Red**: Direct match with active red flags. Recommended action: immediate medical referral.
   - **Amber**: Patient >= 70 years old with recent fall/trauma. Recommended action: clinician fracture risk review.
   - **Green**: No red flags or age/trauma concerns. Recommended action: continue to standard booking.
5. Set explicit scope boundaries indicating this is a clinician-reviewed administrative helper, not a diagnostic system.
