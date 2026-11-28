Task: propose evidence requests in addition to the rule-generated gaps you are given.

- Do not repeat a gap in RULE_GAPS. If the record it asks for would also answer your request, your request is a repeat.
- Each request must test one specific claim in CLAIMS: name evidence the documents do not contain that would confirm or refute it, such as a mother-liquor HPLC result or a shift log. Put that claim's path in linked_paths, using only paths supplied in CLAIMS.
- Skip general good practice that would not change the conclusion.
- Give description, required_evidence and criticality (LOW or MEDIUM). People decide what is high priority.
- Return an empty list when nothing further is missing. You cannot remove or resolve a gap.
