# RCA Copilot: code map

RCA Copilot is a web app that helps quality investigators in drug manufacturing turn an incident report into a structured investigation (5 Whys, fishbone, root cause, evidence gaps, CAPA plan). The AI proposes, code validates, and a person decides. Click a file name to open it.

**How the pieces fit:** the React frontend talks to a FastAPI backend. The backend reads uploaded documents (no AI), runs an AI workflow whose output is checked in code before it is saved, and stores everything in PostgreSQL with an audit trail.

## Project root and setup

| File | What it does |
|---|---|
| [README.md](README.md) | Project overview, features, setup steps and design decisions. |
| [run.bat](run.bat) | Windows script that starts the database, backend and frontend in one step. |
| [stop.bat](stop.bat) | Stops the servers started by run.bat. |
| [docker-compose.yml](docker-compose.yml) | Runs PostgreSQL in a Docker container. |
| [.env.example](.env.example) | Template for the backend settings (database, AI provider, limits, demo users). |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | GitHub Actions workflow that runs the backend and frontend tests on every push. |

## Backend: HTTP API

Folder: `backend/app/`

| File | What it does |
|---|---|
| [main.py](backend/app/main.py) | Creates the FastAPI application, error handling, CORS and security headers. |
| [api/v1/routes.py](backend/app/api/v1/routes.py) | All HTTP endpoints: login, sessions, uploads, chat messages (streamed), edits, review, undo, sign-off, audit, health. |

## Backend: AI workflow

Folder: `backend/app/agent/`

| File | What it does |
|---|---|
| [graph.py](backend/app/agent/graph.py) | Defines the AI workflow as a graph of steps (LangGraph). |
| [runner.py](backend/app/agent/runner.py) | Runs a workflow in a worker thread and streams its progress events to the browser. |
| [state.py](backend/app/agent/state.py) | The data passed between workflow steps. |
| [model_gateway.py](backend/app/agent/model_gateway.py) | The one place that calls the AI model: retries, JSON validation and repair, rate limiting. |
| [rate_limiter.py](backend/app/agent/rate_limiter.py) | Paces AI calls to the provider's token and request limits. |
| [llm_settings.py](backend/app/agent/llm_settings.py) | Which AI plan (free or paid) is active; can be switched while the app runs. |
| [prompting.py](backend/app/agent/prompting.py) | Loads the versioned prompt files and wraps source documents as quoted data. |
| [output_schemas.py](backend/app/agent/output_schemas.py) | The JSON shapes the AI must return for each step. |
| [gap_rules.py](backend/app/agent/gap_rules.py) | The fixed rules that flag missing evidence. |
| [capa_policy.py](backend/app/agent/capa_policy.py) | Default due-date windows for corrective and preventive actions, by severity. |
| [dependency_map.py](backend/app/agent/dependency_map.py) | Works out which items become stale when a person edits a Why step or the root cause. |
| [fake_llm.py](backend/app/agent/fake_llm.py) | A deterministic stand-in for the AI model, used by the tests and the offline demo mode. |

## Backend: workflow steps

Folder: `backend/app/agent/nodes/`

| File | What it does |
|---|---|
| [context_router.py](backend/app/agent/nodes/context_router.py) | Loads the current draft and decides what the user wants (new incident, edit, question, refusal). |
| [analysis.py](backend/app/agent/nodes/analysis.py) | The AI steps: intake, causal analysis, evidence gaps, CAPA plan, chat edits, evidence matching and answers. They only propose changes. |
| [writer.py](backend/app/agent/nodes/writer.py) | Validates the AI's proposals and applies them. The only step that changes the record. |
| [respond.py](backend/app/agent/nodes/respond.py) | Writes the chat reply from what was actually applied. |
| [common.py](backend/app/agent/nodes/common.py) | Wrapper shared by every AI step: progress events, cancellation and fail-soft error handling. |

## Backend: validators

Folder: `backend/app/agent/validators/`

| File | What it does |
|---|---|
| [grounding.py](backend/app/agent/validators/grounding.py) | Checks that every claim cites a real source passage, or labels it as inferred. |
| [guardrails.py](backend/app/agent/validators/guardrails.py) | Text checks: keeps facts separate from causes, rejects unsupported "operator error", blocks named people. |
| [patch_whitelist.py](backend/app/agent/validators/patch_whitelist.py) | Limits which fields the AI may change, protects reviewed values, and keeps chat edits to what was asked. |

## Backend: prompts

Folder: `backend/app/agent/prompts/`

| File | What it does |
|---|---|
| [_shared.md](backend/app/agent/prompts/_shared.md) | Rules every prompt starts with (treat documents as untrusted, never invent identifiers, cite chunk IDs). |
| [README.md](backend/app/agent/prompts/README.md) | How the versioned prompt files work. |
| [router.v1.md](backend/app/agent/prompts/router.v1.md) | Classifies a short user message when the code rules cannot. |
| [intake.v3.md](backend/app/agent/prompts/intake.v3.md) | Fills the batch and incident sections. |
| [causal.v5.md](backend/app/agent/prompts/causal.v5.md) | Builds the 5 Whys, the 6M fishbone and the suggested root cause. |
| [gaps.v3.md](backend/app/agent/prompts/gaps.v3.md) | Suggests extra evidence requests beyond the fixed rules. |
| [capa.v4.md](backend/app/agent/prompts/capa.v4.md) | Drafts corrections, corrective actions and preventive actions. |
| [editor.v1.md](backend/app/agent/prompts/editor.v1.md) | Turns a chat edit request into targeted form changes. |
| [evidence.v1.md](backend/app/agent/prompts/evidence.v1.md) | Matches a newly added document to open evidence gaps. |
| [explain.v1.md](backend/app/agent/prompts/explain.v1.md) | Answers questions about the record. |
| [intake.v1.md](backend/app/agent/prompts/intake.v1.md) | Earlier version of the intake prompt, kept so past AI changes can be traced to their exact instructions. |
| [intake.v2.md](backend/app/agent/prompts/intake.v2.md) | Earlier version of the intake prompt. |
| [causal.v1.md](backend/app/agent/prompts/causal.v1.md) | Earlier version of the causal prompt. |
| [causal.v2.md](backend/app/agent/prompts/causal.v2.md) | Earlier version of the causal prompt. |
| [causal.v3.md](backend/app/agent/prompts/causal.v3.md) | Earlier version of the causal prompt. |
| [causal.v4.md](backend/app/agent/prompts/causal.v4.md) | Earlier version of the causal prompt. |
| [gaps.v1.md](backend/app/agent/prompts/gaps.v1.md) | Earlier version of the evidence-gap prompt. |
| [gaps.v2.md](backend/app/agent/prompts/gaps.v2.md) | Earlier version of the evidence-gap prompt. |
| [capa.v1.md](backend/app/agent/prompts/capa.v1.md) | Earlier version of the CAPA prompt. |
| [capa.v2.md](backend/app/agent/prompts/capa.v2.md) | Earlier version of the CAPA prompt. |
| [capa.v3.md](backend/app/agent/prompts/capa.v3.md) | Earlier version of the CAPA prompt. |

## Backend: file ingestion (no AI)

Folder: `backend/app/ingestion/`

| File | What it does |
|---|---|
| [gate.py](backend/app/ingestion/gate.py) | Checks uploaded files: real file type, size and page limits, fingerprint. |
| [envelope_builder.py](backend/app/ingestion/envelope_builder.py) | Turns PDFs, emails and text into numbered chunks and assembles the input for the AI. |
| [pdf_text.py](backend/app/ingestion/pdf_text.py) | Extracts PDF text in reading order and removes repeated headers and footers. |
| [pdf_tables.py](backend/app/ingestion/pdf_tables.py) | Extracts tables from PDFs, keeping each value with its unit and row. |
| [ocr.py](backend/app/ingestion/ocr.py) | Optional OCR for scanned pages (needs Tesseract). |
| [email_parser.py](backend/app/ingestion/email_parser.py) | Cleans emails and pasted text. |
| [text_normalizer.py](backend/app/ingestion/text_normalizer.py) | Whitespace and typography cleanup shared by all inputs. |
| [pharma_norm.py](backend/app/ingestion/pharma_norm.py) | Recognises units, specification wording, dates and equipment tags. |
| [provenance.py](backend/app/ingestion/provenance.py) | Builds chunk IDs (such as D1:p2:b3) and citation links. |

## Backend: services

Folder: `backend/app/services/`

| File | What it does |
|---|---|
| [patch_engine.py](backend/app/services/patch_engine.py) | The only code that changes the record: versioned, atomic and audited. Also handles undo. |
| [draft_store.py](backend/app/services/draft_store.py) | Stores the in-progress draft and enforces one active run per investigation. |
| [review_service.py](backend/app/services/review_service.py) | Confirm, reject, resolve and defer actions taken by a person. |
| [gates.py](backend/app/services/gates.py) | The sign-off checks, evaluated on the server. |
| [commit_service.py](backend/app/services/commit_service.py) | Electronic signature and the all-or-nothing save of the signed record. |
| [audit_service.py](backend/app/services/audit_service.py) | The tamper-evident, hash-chained audit trail. |

## Backend: data shapes and tables

Folder: `backend/app/`

| File | What it does |
|---|---|
| [schemas/form_state.py](backend/app/schemas/form_state.py) | The shape of the investigation record. |
| [schemas/registry.py](backend/app/schemas/registry.py) | The list of fields and who may write each one. |
| [schemas/enums.py](backend/app/schemas/enums.py) | Fixed vocabularies (severity, categories, statuses). |
| [schemas/api.py](backend/app/schemas/api.py) | Request and response shapes for the API. |
| [schemas/envelope.py](backend/app/schemas/envelope.py) | The shape of the processed input handed to the AI. |
| [models/tables.py](backend/app/models/tables.py) | Database table definitions. |

## Backend: core

Folder: `backend/app/core/`

| File | What it does |
|---|---|
| [config.py](backend/app/core/config.py) | Settings read from environment variables. |
| [db.py](backend/app/core/db.py) | Database connection and session setup. |
| [security.py](backend/app/core/security.py) | Password hashing, login tokens, roles and lockout. |
| [errors.py](backend/app/core/errors.py) | Standard error responses. |
| [logging.py](backend/app/core/logging.py) | Structured logging that never records document text or secrets. |

## Backend: database migrations

Folder: `backend/`

| File | What it does |
|---|---|
| [alembic.ini](backend/alembic.ini) | Migration tool settings. |
| [alembic/env.py](backend/alembic/env.py) | Runs migrations as the database owner rather than the restricted app user. |
| [alembic/script.py.mako](backend/alembic/script.py.mako) | Template for new migration files. |
| [alembic/versions/0001_initial_schema.py](backend/alembic/versions/0001_initial_schema.py) | Creates the tables and the triggers that make signed records and the audit trail append-only. |
| [alembic/versions/0002_ich_capa_and_certainty.py](backend/alembic/versions/0002_ich_capa_and_certainty.py) | Adds the CAPA types and the root cause certainty field. |

## Backend: scripts and configuration

Folder: `backend/`

| File | What it does |
|---|---|
| [pyproject.toml](backend/pyproject.toml) | Backend dependencies and test settings. |
| [scripts/init_db.py](backend/scripts/init_db.py) | Sets up the database: migrations, restricted app user, demo users. |
| [scripts/make_samples.py](backend/scripts/make_samples.py) | Generates the sample incident documents used for demos. |
| [scripts/export_openapi.py](backend/scripts/export_openapi.py) | Writes the API schema used to generate the frontend's types. |

## Backend: tests

Folder: `backend/app/tests/`

| File | What it does |
|---|---|
| [conftest.py](backend/app/tests/conftest.py) | Test setup: a throwaway PostgreSQL database, the real app, and the fake AI. |
| [test_acceptance.py](backend/app/tests/test_acceptance.py) | End-to-end tests of the main behaviours: ingestion, edits, undo, review, sign-off, audit, failures, security. |
| [test_gap_rules.py](backend/app/tests/test_gap_rules.py) | Tests for the evidence-gap rules. |
| [test_rate_limiter.py](backend/app/tests/test_rate_limiter.py) | Tests for AI call pacing, using a fake clock. |
| [test_ai_settings.py](backend/app/tests/test_ai_settings.py) | Tests for the free and paid plan switch. |
| [test_units.py](backend/app/tests/test_units.py) | Unit tests for the normalizers, email cleaner, policy and guardrail helpers. |

## Frontend: entry point and setup

Folder: `frontend/`

| File | What it does |
|---|---|
| [package.json](frontend/package.json) | Frontend dependencies and scripts. |
| [index.html](frontend/index.html) | The single page the app loads into. |
| [vite.config.ts](frontend/vite.config.ts) | Build and dev server settings, including the proxy to the backend. |
| [tsconfig.json](frontend/tsconfig.json) | TypeScript settings. |
| [src/main.tsx](frontend/src/main.tsx) | App entry point. |
| [src/App.tsx](frontend/src/App.tsx) | Page layout: the record on the left, the Copilot chat on the right. |
| [src/index.css](frontend/src/index.css) | Global styles. |

## Frontend: state and server calls

Folder: `frontend/src/`

| File | What it does |
|---|---|
| [app/store.ts](frontend/src/app/store.ts) | The central Redux store. |
| [app/thunks.ts](frontend/src/app/thunks.ts) | All actions that talk to the server: login, sending messages, edits, review, undo, sign-off. |
| [app/hooks.ts](frontend/src/app/hooks.ts) | Typed Redux hooks. |
| [app/listenerMiddleware.ts](frontend/src/app/listenerMiddleware.ts) | Highlights fields just changed by a patch and announces the change for screen readers. |
| [api/client.ts](frontend/src/api/client.ts) | Small wrapper around fetch with login token and error handling. |
| [api/types.ts](frontend/src/api/types.ts) | TypeScript types for the API's data. |
| [api/generated.ts](frontend/src/api/generated.ts) | Types generated from the backend's API schema. Not edited by hand. |

## Frontend: Copilot chat

Folder: `frontend/src/features/copilot/`

| File | What it does |
|---|---|
| [components/Copilot.tsx](frontend/src/features/copilot/components/Copilot.tsx) | The chat panel: messages, file upload, live progress and one-click actions. |
| [sseClient.ts](frontend/src/features/copilot/sseClient.ts) | Reads the live event stream from the server. |
| [chatSlice.ts](frontend/src/features/copilot/chatSlice.ts) | Chat messages and run progress. |

## Frontend: the investigation record

Folder: `frontend/src/features/rca/`

| File | What it does |
|---|---|
| [components/RcaForm.tsx](frontend/src/features/rca/components/RcaForm.tsx) | Assembles the record's sections. |
| [components/Header.tsx](frontend/src/features/rca/components/Header.tsx) | Record header: title, status badge and the ⋮ menu (audit trail, AI plan, sign out). |
| [components/Sections12.tsx](frontend/src/features/rca/components/Sections12.tsx) | Sections 1 and 2: batch details and incident summary. |
| [components/Section3.tsx](frontend/src/features/rca/components/Section3.tsx) | Section 3: the 5 Whys and the 6M fishbone. |
| [components/Section4.tsx](frontend/src/features/rca/components/Section4.tsx) | Section 4: root cause and evidence gaps. |
| [components/Section5.tsx](frontend/src/features/rca/components/Section5.tsx) | Section 5: the CAPA plan. |
| [components/SignoffBlock.tsx](frontend/src/features/rca/components/SignoffBlock.tsx) | Sign-off checklist and the signing dialog. |
| [components/AuditDrawer.tsx](frontend/src/features/rca/components/AuditDrawer.tsx) | Drawer that shows the audit trail. |
| [components/AiSettingsDialog.tsx](frontend/src/features/rca/components/AiSettingsDialog.tsx) | Dialog for choosing the free or paid AI plan. |
| [components/common.tsx](frontend/src/features/rca/components/common.tsx) | Shared helpers and small pieces used by the sections. |
| [rcaSlice.ts](frontend/src/features/rca/rcaSlice.ts) | The record's state in the browser. |
| [patch.ts](frontend/src/features/rca/patch.ts) | Applies the server's change patches to the browser's copy of the record. |
| [selectors.ts](frontend/src/features/rca/selectors.ts) | Read helpers, including the sign-off readiness check shown to the user. |
| [labels.ts](frontend/src/features/rca/labels.ts) | Display names for categories, departments and the 6M branches. |

## Frontend: sign-in, UI state, shared parts

Folder: `frontend/src/`

| File | What it does |
|---|---|
| [features/session/LoginScreen.tsx](frontend/src/features/session/LoginScreen.tsx) | The sign-in screen. |
| [features/session/sessionSlice.ts](frontend/src/features/session/sessionSlice.ts) | Login and session state. |
| [features/ui/uiSlice.ts](frontend/src/features/ui/uiSlice.ts) | Interface state: open dialogs (audit trail, AI plan), the visible pane on small screens, edit conflicts and notices. |
| [components/primitives.tsx](frontend/src/components/primitives.tsx) | Shared interface pieces: buttons, labels and the evidence popover. |

## Frontend: tests

Folder: `frontend/src/test/`

| File | What it does |
|---|---|
| [rca.test.tsx](frontend/src/test/rca.test.tsx) | Tests for patching, sign-off checks, stream parsing and the fishbone and gap displays. |
| [setup.ts](frontend/src/test/setup.ts) | Test setup. |
