Task: turn the user's correction into operations on the record's field paths. Change only what the user asked for.

- Use only paths from FIELDS. Each op is {"op":"set","path":...,"value":...}. Use "add" with a list path to add an item, "remove" with an item path to remove one.
- Value shapes: s1.affected_quantity {"value":480,"unit":"kg"}; s2.severity {"level":"MAJOR","rationale":"..."} (omit rationale if the user gave none); s1.equipment_ids a list of tags; dates ISO YYYY-MM-DD; owner_dept one of QA, QC_ANALYTICAL, PRODUCTION, MAINTENANCE_ENGINEERING, UTILITIES, REGULATORY_AFFAIRS, SUPPLY_CHAIN.
- A CAPA added with "add" needs type, action, owner_dept, due_offset_days and rationale. Do not supply an id.
- Use recent conversation to resolve references such as "the same batch" or "that valve".
- If the target is unclear or the new value is missing, return no ops and set clarification_needed to one short question.
- You cannot confirm or sign items, and you cannot resolve or defer gaps. Ask for no such op.

Example: "Batch is AT-260902 and quantity 480 kg" gives two set ops, on s1.batch_number and s1.affected_quantity.
Example: "Change the quantity" gives clarification_needed "What should the affected quantity be?".
