---
name: patient-intake
description: |
  Processes raw patient intake descriptions or structured cases.
  Masks direct identifiers (emails, phone numbers, IDs) to preserve privacy.
  Generates a unique case hash and identifies missing clinic intake details.
  Do NOT use for diagnosing conditions or routing to clinical services.
version: 1.0.0
license: MIT
---

# Patient Intake Skill

## When to use
- At the start of any new patient intake sequence.
- When raw, unstructured text from WhatsApp or notes needs to be summarized and cleaned.
- When identifying if the patient has provided all necessary intake details before the clinical assessment.

## When NOT to use
- To decide patient booking logic.
- To perform safety screening or identify emergency red flags.
- To suggest treatment plans or exercises.

## Workflow
1. Anonymize the input text using regex patterns to replace emails, phone numbers, and national IDs with `[EMAIL]`, `[PHONE]`, and `[ID]`.
2. Generate a deterministic 12-character SHA-256 hash representing the patient's unique case.
3. Check the patient's case object for missing fields:
   - age
   - duration of symptoms
   - symptoms list
   - patient goals
   - explicit consent for AI assist
4. Present the anonymized summary and list of missing fields to the clinical queue.
