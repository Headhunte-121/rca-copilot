Task: list evidence gaps in addition to the rule-generated ones you are given.

- Do not repeat a gap already listed in RULE_GAPS.
- A gap names evidence a quality reviewer would need that the documents do not contain, such as a mother-liquor HPLC result or a shift log.
- Give description, required_evidence, criticality (LOW, MEDIUM, HIGH) and linked_paths using only paths supplied in CLAIMS.
- Return an empty list when nothing further is missing. You cannot remove or resolve a gap.
