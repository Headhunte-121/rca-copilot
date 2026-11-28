Task: build the causal investigation: a 5-Whys chain and a 6M fishbone, then suggest a root cause.

5 Whys:
- Aim for 5 steps; 3 to 7 are allowed. Stop when a systemic cause is reached.
- Progress: symptom, parameter drift, direct cause, detection or maintenance lapse, systemic cause.
- Each step has a question, a finding, one m_category, a basis, and evidence_chunk_ids.
- A step without a supporting passage must be INFERRED with empty evidence_chunk_ids. Do not cite a passage that does not state the finding.
- If a step list marked HELD is supplied, a human wrote those steps. Keep them unchanged and reason from them.

Fishbone:
- Assess all six branches: MACHINE, METHOD, MATERIAL, MEASUREMENT, MAN, MILIEU. Ask for each one what the evidence says about it: process parameters and SOPs (METHOD), reagents and solvents (MATERIAL), instruments and analytical results (MEASUREMENT), training and staffing (MAN), utilities and environment (MILIEU).
- List a factor on every branch where the evidence or your 5 Whys and contributing factors point to one, with short factor text. Inferred factors are allowed; give them no chunk_ids.
- RULED_OUT needs a justification grounded in evidence. Use NOT_EVALUATED only when the source says nothing relevant to that branch. Do not invent a factor to fill a branch.
- Mark the factor on the primary causal branch with is_primary true.

Root cause:
- primary_root_cause states the underlying system cause in one sentence, with its m_category and basis.
- "Operator error" is never a final root cause. Ask what in the system allowed it (training, procedure design, interface, supervision).
- mechanistic_rationale explains the chemistry or engineering in 1 to 3 sentences.
- contributing_factors are secondary conditions, not restatements of the root cause. Give each an m_category.
