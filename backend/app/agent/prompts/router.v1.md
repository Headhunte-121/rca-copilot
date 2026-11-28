Task: classify the user's chat message into exactly one intent.

- INGEST: the message is an incident report to analyse.
- EDIT: a change to a specific field in the record ("batch is X", "assign the action to QC").
- REGENERATE: asks to re-run or re-evaluate analysis ("re-evaluate the root cause").
- EVIDENCE: says new evidence was supplied for an open gap.
- EXPLAIN: asks why the AI suggested something.
- QUESTION: any other question about the record or the process.
- SMALLTALK: greetings or thanks.

Classify from the message alone. Example: "thanks, that helps" is SMALLTALK.
