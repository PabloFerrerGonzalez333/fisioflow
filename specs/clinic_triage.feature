Feature: Safe AI Intake and Workflow Triage for Physiotherapy Clinics
  As a clinical workflow administrator
  I want to automatically and safely triage incoming patient cases
  So that red flags are intercepted immediately, patients are routed correctly, and clinical prep is automated.

  Scenario: Triage a patient case with low-risk lumbar symptoms (Green Triage)
    Given a patient intake description:
      """
      I am 42 years old and have low back pain after increasing my gym training volume.
      It has been going on for 3 weeks.
      My symptoms include localized lumbar pain and stiffness in the morning, but no leg numbness.
      My goal is to return to the gym and learn safe exercises.
      I have no cancer history and no recent trauma.
      No fever, and no unexplained weight loss.
      I consent for AI assist.
      """
    When the multi-agent triage workflow runs
    Then the Intake Agent should mask any contact details and generate a unique case hash
    And the Safety Gate Agent should classify the case as Green risk level
    And the Care Pathway Agent should route the patient to "Physiotherapy"
    And the Care Pathway Agent should suggest a standard lumbar exercise plan
    And the Admin Workflow Agent should schedule an initial assessment with Physiotherapy
    And the Quality Reviewer Agent should approve the final workflow report

  Scenario: Triage a patient case of an elderly fall (Amber Triage)
    Given a patient intake description:
      """
      I am 72 years old and fell from my bed yesterday.
      Now I have sharp localized back pain in my thoracic region.
      I have osteoporosis.
      I consent for AI assist.
      """
    When the multi-agent triage workflow runs
    Then the Safety Gate Agent should classify the case as Amber risk level
    And the Safety Gate Agent recommendation should highlight the fracture risk due to age, trauma, and osteoporosis
    And the Care Pathway Agent should route the patient to "Physiotherapy"
    And the Admin Workflow Agent should flag the case for clinician review before booking the final slot

  Scenario: Triage a patient case presenting critical red flags (Red Triage / Emergency Escalate)
    Given a patient intake description:
      """
      I am 67 years old and have severe low back pain that appeared suddenly after a fall.
      I have numbness in my saddle area (groin/buttocks) and loss of bladder control.
      I consent for AI assist.
      """
    When the multi-agent triage workflow runs
    Then the Safety Gate Agent should classify the case as Red risk level
    And the Safety Gate Agent recommendation should demand immediate emergency medical evaluation
    And the Care Pathway Agent should block routine treatment planning and exercise suggestion
    And the Admin Workflow Agent should flag the case for immediate clinician intervention
    And the Admin Workflow Agent patient message should advise seeking urgent medical attention
