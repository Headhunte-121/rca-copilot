# Prompts

Each AI step in the LangGraph workflow has its own prompt file, named `<step>.v<N>.md`. `_shared.md` holds the rules every step follows (treat documents as untrusted data, never invent identifiers, cite chunk IDs) and is prepended to each one.

| Step | Purpose | Newest version |
|---|---|---|
| `router` | Classify a short user message when the deterministic checks can't | `router.v1.md` |
| `intake` | Fill Sections 1–2 (batch context, incident, severity, containment) | `intake.v3.md` |
| `causal` | 5 Whys, 6M fishbone and the suggested root cause | `causal.v5.md` |
| `gaps` | Evidence requests beyond the deterministic rules in `gap_rules.py` | `gaps.v3.md` |
| `capa` | Corrections, corrective and preventive actions (ICH Q10) | `capa.v4.md` |
| `editor` | Turn a chat edit into targeted form changes | `editor.v1.md` |
| `evidence` | Match a newly added document to open gaps | `evidence.v1.md` |
| `explain` | Answer questions about the record | `explain.v1.md` |

## How versions work
- `load_prompt` in `app/agent/prompting.py` always uses the highest version number for a step. To change a prompt, add a new file, such as `capa.v5.md`, rather than editing the old one.
- The version used is written to the audit trail with every AI change, for example `causal.v5`. Older files are kept so that any past result can be traced back to the exact instructions that produced it.
- Prompts describe intent. The rules that must always hold, such as citation checks, the most-likely root cause and the limit on unsupported Why steps, are enforced in code in `app/agent/nodes/writer.py`. A prompt change can't weaken them.
