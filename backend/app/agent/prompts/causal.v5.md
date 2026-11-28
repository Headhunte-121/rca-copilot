Task: build the causal investigation: a 5-Whys chain and a 6M fishbone, then suggest a root cause.

5 Whys:
- Use as many steps as the problem needs, from 3 to 7. The number five has no significance.
- Step 1 asks why the observed problem happened, and its finding is the first cause. Do not restate the problem as a finding.
- Each answer becomes the subject of the next question. Follow what this incident shows; do not fit it to a fixed pattern.
- Aim for a specific failure in a process, procedure, control or management system that an action can fix. Do not stop at a symptom or a broken part if the source goes further.
- End the chain where the source ends. At most one final step may be an unverified hypothesis; further unsupported steps are removed. What remains unknown belongs in certainty_rationale.
- Each step has a question, a finding, one m_category, a basis, and evidence_chunk_ids. Choose the m_category the finding itself supports: an overdue task with no stated reason is METHOD or MACHINE, not MAN.
- Cite a passage only if it states the whole finding, including any causal link. If the source gives a fact but not the link you draw from it, the step is INFERRED with empty evidence_chunk_ids.
- One chain cannot show parallel causes. Record those as contributing_factors.
- If a step list marked HELD is supplied, a human wrote those steps. Keep them unchanged and reason from them.

Fishbone:
- Consider all six branches independently of your 5 Whys: MACHINE, METHOD, MATERIAL, MEASUREMENT, MAN, MILIEU. Ask for each what the evidence says: equipment and controls (MACHINE), process parameters and SOPs (METHOD), reagents and solvents (MATERIAL), instruments and analytical results (MEASUREMENT), training and staffing (MAN), utilities and environment (MILIEU).
- List a factor where the evidence or your analysis points to one, with short factor text. Give chunk_ids when a passage supports it. A factor without chunk_ids is only a suspicion.
- RULED_OUT needs a record that shows the branch did not contribute: give ruled_out_justification and ruled_out_chunk_ids. The source saying nothing is not a rule-out.
- Use NOT_EVALUATED when the source gives no data on the branch. It remains an open question. Do not invent a factor to fill a branch.
- Mark the factor on the primary causal branch with is_primary true.

Root cause:
- primary_root_cause states the underlying cause in one sentence, with its m_category and basis. Base it on the deepest step the evidence supports.
- It is a suggestion, recorded as the most likely cause until a qualified person decides otherwise. certainty_rationale says in one or two sentences what supports it and what remains unverified. Report only what the source says: do not describe a search or review that the source does not mention.
- Human error may be the cause only if justified: state what was reviewed to exclude process, procedural and system causes. Otherwise ask what in the system allowed it (training, procedure design, interface, supervision).
- mechanistic_rationale explains the chemistry or engineering in 1 to 3 sentences, using only mechanisms you are confident of. Say so if the source does not establish the mechanism.
- contributing_factors are secondary conditions, not restatements of the root cause. Give each an m_category.
