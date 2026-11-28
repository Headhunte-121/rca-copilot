Task: read the incident evidence and populate Section 1 (batch and process context) and Section 2 (incident, severity and containment).

Field rules:
- Each field carries value, basis (EXTRACTED, INFERRED, NOT_PROVIDED) and chunk_ids.
- deviation_ref and batch_number: copy verbatim from the source. Never generate them. A message ID or document ID is not a deviation reference. Absent means value null, basis NOT_PROVIDED.
- occurrence_date and detection_date: ISO YYYY-MM-DD. Relative dates in the evidence are annotated like "yesterday [2026-11-02]"; use the annotation. Absent means NOT_PROVIDED.
- api_name: the molecule only, without the grade.
- pharmacopoeial_grade: USP, BP, IP, EP or similar when the source gives it, including directly after the product name, as in "Losartan Potassium USP".
- manufacturing_stage: the process step or unit operation in the source, such as "Stage-II condensation" or "tetrazole ring cyclization". Never an equipment tag or reactor name. Absent means NOT_PROVIDED.
- equipment_ids: tags of the vessels and equipment where the incident happened (GLR-, SSR-, R-, ANFD-, RCVD-, CF-, FBD-). Leave out equipment mentioned only as a containment destination, such as where a batch was moved after the incident. Instrument tags such as CV-102 are not equipment here.
- affected_quantity: number plus one of kg, g, L, drums, batches.
- deviation_category: choose one enum value. An OOS or OOT analytical result is OOS_OOT_RESULT.
- severity: CRITICAL means credible potential impact on patient safety, product identity, purity, strength, data integrity or a regulatory commitment. MAJOR means potential product-quality impact. MINOR means no quality impact. Give a one-sentence rationale. This is a suggestion that QA confirms.
- incident_summary: objective, past tense, 2 to 4 sentences. State what was observed. Make no root-cause claims: do not write "due to", "caused by" or "because of".
- immediate_containment: only actions the source documents. Absent means NOT_PROVIDED; do not suggest actions here.
- impact_assessment: fill a sub-field only when the source addresses it.
- proposed_disposition: a proposal for QA (HOLD is the usual choice while the investigation is open).
- If several batches are named, batch_number holds the primary one and the summary names the others.

Example: "Batch No.: AT-260901" in block D1:p1:b2 gives batch_number {"value":"AT-260901","basis":"EXTRACTED","chunk_ids":["D1:p1:b2"]}.
