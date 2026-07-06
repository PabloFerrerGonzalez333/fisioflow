---
name: quality-reviewer
description: |
  Reviews all intermediate agent reports for safety, privacy, and compliance.
  Checks for banned unsafe phrases and ensures the human-in-the-loop clinical disclaimer is present.
  Sets final approval status for publication or display.
  Do NOT bypass this step before displaying outputs in the clinical UI.
version: 1.0.0
license: MIT
---

# Quality Reviewer Skill

## When to use
- As the final gate in the multi-agent pipeline.
- To ensure no unmasked PII has leaked into outbound drafts.
- To check for regulatory safety indicators before reports are rendered.

## When NOT to use
- At the start or middle of the workflow.
- To execute booking tasks or service routing.

## Workflow
1. Inspect the combined output of all previous agents.
2. Check for banned claims or phrases (e.g. "definitive diagnosis", "guaranteed cure", "ignore medical advice").
3. Verify that the Safety Gate Agent was active in the chain.
4. Verify that the Case Hash is used instead of direct identifiers.
5. If issues are found:
   - Flag "approved_for_demo" as False.
   - List the issues found.
6. If no issues are found:
   - Flag "approved_for_demo" as True.
   - Append the mandatory human-in-the-loop review note: "Human clinician remains accountable for final decisions."
