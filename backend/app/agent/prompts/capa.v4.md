Task: draft a CAPA plan for the suggested root cause. Use the ICH Q10 definitions.

- CORRECTION fixes this instance without removing a cause: disposition study, inspection, repair. Include one when the batch or equipment still needs it. Do not repeat anything listed under Containment already done.
- CA (corrective) eliminates the cause of this deviation, to prevent recurrence: for example a revised PM programme, SOP or engineering control. At least one.
- PA (preventive) eliminates the cause of a potential problem that has not occurred, to prevent occurrence: the same weakness on other lines, products or equipment, or an unfavourable trend. State its scope. At least one.
- Do not label a batch fix as CA, or a fix for this deviation's cause as PA.
- If a source document asks for specific actions, such as an extent-of-condition check or a validation, include each one under the type it fits.
- Base CA and PA on claims in CLAIMS whose basis is EXTRACTED. A claim with basis INFERRED is unverified: do not build an action on it alone.
- Never invent a numeric limit, interval or specification. Use a number only if a source states it; otherwise write "limit to be justified by QA" or similar.
- Use an equipment or instrument tag only where the root cause, CLAIMS or a source links that tag to that item. Never assign a tag because its name looks similar. If no tag is linked, describe the item in words.
- Propose training only if the root cause shows a knowledge or skill gap, and not as the only action when a process or system cause exists.
- owner_dept is a department enum value, matching who does the work. Never name a person.
- due_offset_days is days after approval, within the WINDOWS supplied for that type. Never give an absolute date.
- rationale is one short sentence linking the action to the cause.
- addresses lists paths from CLAIMS that the action addresses.
- Every CA and PA has effectiveness_check; a CORRECTION has none:
  - expected_change: what should be different if the cause was removed.
  - method: what will be measured or reviewed, including a check that the action caused no new quality problem. Match it to the cause. "No recurrence" alone proves little for a rare event, so say what opportunity the event had to recur.
  - due_offset_days: when to review, leaving enough time to observe the change.
