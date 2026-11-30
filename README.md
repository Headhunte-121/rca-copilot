# RCA Copilot: AI-Assisted Root Cause Analysis & CAPA

[![CI](https://github.com/Headhunte-121/rca-copilot/actions/workflows/ci.yml/badge.svg)](https://github.com/Headhunte-121/rca-copilot/actions/workflows/ci.yml)

An AI copilot for investigating quality incidents in pharmaceutical API (Active Pharmaceutical Ingredient) manufacturing. Give it an incident memo, a PDF report or an email, and it drafts the investigation record: batch context, a 5 Whys chain and 6M fishbone, a suggested root cause, missing evidence, and a CAPA plan. A person reviews every item, and a Qualified Person signs before the record is saved.

> **Student project.** Built by Nikhil Gavel as a technical assessment. It demonstrates the controls a regulated workflow needs, but it is not a validated GxP system. All sample data is fictional.

![RCA Copilot after analysing a sample incident memo: the form on the left, the AI copilot on the right](docs/screenshots/01-overview.png)

---

## Contents
- [Features](#features)
- [Screenshots](#screenshots)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [AI plan: free or paid](#ai-plan-free-or-paid)
- [Using the app](#using-the-app)
- [Project structure](#project-structure)
- [Testing](#testing)
- [Design decisions](#design-decisions)
- [Limitations](#limitations)

## Features

**Input and extraction**
- Accepts PDF documents, pasted text and `.eml` emails, with optional OCR for scanned PDFs.
- Extracts text without AI, so ingestion is repeatable and testable. Each passage gets an ID such as `D1:p2:b3` (document 1, page 2, block 3).
- Fills the form from the source, and links each field back to the passage it came from.

**AI-assisted investigation**
- **5 Whys:** each step shows its evidence or is flagged as inferred. At most one unverified step may end the chain.
- **6M fishbone:** Machine, Method, Material, Measurement, Man and Milieu, each identified, suspected, ruled out or not evaluated.
- **Root cause:** always suggested as "most likely", with the basis stated. Only a person can mark it as the actual cause.
- **Missing evidence:** twelve deterministic rules plus case-specific AI suggestions, each linked to the claim it affects.
- **CAPA plan:** Corrections, Corrective Actions and Preventive Actions following ICH Q10, with owners, severity-based target windows and effectiveness checks.

**Review and record keeping**
- Edit by chatting with the copilot or directly in the form. Each change is shown, versioned and can be undone.
- The AI refuses to confirm, sign or approve anything. Those decisions belong to a person.
- E-signature with password re-entry, then an atomic write to relational tables protected by database triggers.
- Hash-chained audit trail recording every change, and whether the AI or a person made it.

**Operations**
- Live progress while the AI works, streamed with server-sent events.
- Free or paid Groq plan, switchable in the app. See [AI plan](#ai-plan-free-or-paid).
- An offline `fake` AI provider, for demos and tests without an API key.

## Screenshots

All output below is real AI output from analysing the fictional sample memo. Everything is still marked as a suggestion, pending review.

| 5 Whys, each step with its evidence | 6M fishbone |
|---|---|
| ![5 Whys chain with source citations and an inferred final step](docs/screenshots/02-five-whys.png) | ![Fishbone with identified, suspected and not evaluated branches](docs/screenshots/03-fishbone.png) |

| Root cause and missing evidence | CAPA plan |
|---|---|
| ![Most likely root cause with basis, and high-priority evidence gaps](docs/screenshots/04-root-cause-and-gaps.png) | ![Correction, corrective and preventive actions with owners and targets](docs/screenshots/05-capa.png) |

<p align="center"><img src="docs/screenshots/06-ai-plan.png" alt="AI plan setting: free or paid Groq plan" width="420"></p>

## How it works

```mermaid
flowchart LR
    U[User] -->|PDF, text, email| FE[React + Redux]
    FE -->|REST + SSE| API[FastAPI]
    API --> ING[Ingestion<br/>no AI]
    API --> LG[LangGraph workflow]
    LG -->|JSON, validated| LLM[Groq LLM]
    LG --> W[Writer<br/>validation + patches]
    W --> DB[(PostgreSQL)]
    W -->|patch events| FE
```

The core rule is **the AI proposes, code validates, a person decides.**

1. **Ingestion** checks the file by its real content, extracts text and tables, and stores numbered chunks.
2. **The LangGraph workflow** routes the request (new incident, edit, question, or a refusal), then runs focused steps:
   - **Intake:** sections 1–2 (batch and incident details)
   - **Causal:** 5 Whys, fishbone and root cause
   - **Gaps:** missing evidence
   - **CAPA:** corrective and preventive plan
3. **The writer node** is the only step that changes the record. It checks citations, rejects unsupported claims and keeps anything a person has confirmed. It then applies each change as a versioned patch.
4. **Patches stream to the browser**, so the form fills in live, and each change is written to the audit trail.
5. **On sign-off,** server-side gates are checked, and the investigation is written in one transaction to append-only tables.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Redux Toolkit, TypeScript, Vite, Tailwind CSS, Radix UI |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| AI | LangGraph with a Postgres checkpointer, Groq (`openai/gpt-oss-120b` for analysis, `openai/gpt-oss-20b` for chat) |
| Database | PostgreSQL 16 (Docker) |
| Documents | pdfplumber, pypdfium2, optional Tesseract OCR |
| Testing | pytest, Vitest, Testing Library |

## Getting started

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- Python 3.11 or newer
- Node.js 20 or newer
- A [Groq API key](https://console.groq.com/keys). It's not needed with `LLM_PROVIDER=fake`.

### 1. Configure
Copy the example settings, then set `GROQ_API_KEY` and `JWT_SECRET`:

```bash
copy .env.example backend\.env
```

### 2. Install
```bash
cd backend && python -m venv venv && venv\Scripts\python -m pip install -e ".[dev]"
```

```bash
cd frontend && npm install
```

### 3. Run
On Windows, `run.bat` does everything: it starts Postgres, waits until it's ready, sets up the database, then starts both servers and opens the app. `stop.bat` shuts them down.

```bash
run.bat
```

To run the steps by hand instead:

```bash
docker compose up -d --wait postgres
```

```bash
cd backend && venv\Scripts\python scripts\init_db.py && venv\Scripts\python scripts\make_samples.py
```

```bash
cd backend && venv\Scripts\python -m uvicorn app.main:app --port 8000
```

```bash
cd frontend && npm run dev
```

Open http://localhost:5173. If something else already uses port 8000, start the backend on another port, and set `BACKEND_URL` (for example `http://localhost:8002`) before `npm run dev`, so the frontend can reach it.

`init_db.py` is safe to re-run. It applies migrations, creates the restricted database role and seeds two demo users:

| Role | Email | Password | Permissions |
|---|---|---|---|
| QP / QA Approver | `qp@demo.local` | `ChangeMe-QP-1` | Everything, including deferring gaps, signing and changing the AI plan |
| Investigator | `investigator@demo.local` | `ChangeMe-INV-1` | Everything except deferring gaps, signing and changing the AI plan |

## AI plan: free or paid

| Plan | API key | Speed |
|---|---|---|
| **Free** (default) | `GROQ_API_KEY` from `backend/.env` | Calls are paced to Groq's free-plan limits (8K tokens a minute, 200K a day per model). A full analysis takes about 1–2 minutes, and at the daily limit the run stops with a clear message. |
| **Paid** | Your own Groq key | No pacing: calls run as fast as Groq allows. Temporary rate-limit errors are still retried. |

**To switch in the app:** sign in as the QP, open the ⋮ menu, and choose **AI plan: free or paid**. For the paid plan, paste your key and save. The key is checked with Groq first, then held in the server's memory only. It is never written to disk, logged or sent back, and the screen shows only its last four characters. A server restart returns to the configured defaults.

**To set a default:** add these to `backend/.env`:

```bash
GROQ_PLAN=paid
GROQ_PAID_API_KEY=your_paid_key
```

## Using the app

1. **Give the incident to the copilot.** Paste text, drop a file onto the copilot panel, or try a sample from the welcome message.
2. **Watch the form fill.** Progress shows each step as it runs.
3. **Review.**
   - Check citations, the 5 Whys and the fishbone.
   - Resolve or defer evidence gaps.
   - Edit by chat, such as "Change the severity to Critical", or with the pencil buttons.
4. **Confirm** the root cause and each CAPA action.
5. **Sign and commit** as the QP. Open high-priority gaps produce a warning and are recorded, and the QP decides.
6. **View the audit trail** from the ⋮ menu.

## Project structure

```text
backend/
  app/
    api/v1/        REST and SSE endpoints
    agent/         LangGraph workflow, nodes, prompts, validators, gap rules, CAPA policy, rate limiter
    ingestion/     File gate, PDF, email and OCR parsing, chunking
    services/      Patch engine, audit chain, commit gates, review and commit
    models/        SQLAlchemy tables
    schemas/       Pydantic models for the form, API and enums
    tests/         pytest suite (uses the offline fake AI)
  alembic/         Migrations, including immutability triggers
  scripts/         init_db.py, make_samples.py, export_openapi.py
frontend/
  src/
    app/           Redux store, thunks, SSE handling
    features/      rca (form), copilot (AI panel), session, ui
    components/    Shared UI primitives
    api/           API client and generated OpenAPI types
docker-compose.yml PostgreSQL
run.bat, stop.bat  Windows start and stop scripts
```

## Testing

The backend tests use the Docker Postgres on port 5432. They create and drop their own `rca_test` database, and use the offline `FakeLLM`, so they need no API key.

```bash
cd backend && venv\Scripts\python -m pytest
```

```bash
cd frontend && npm test
```

GitHub Actions runs both suites, plus the frontend type check, on every push and pull request. See [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

After changing an API schema, regenerate the frontend types:

```bash
cd frontend && npm run gen:types
```

## Design decisions

| Decision | Why |
|---|---|
| Ingestion uses no AI | Extraction must be repeatable, and citations depend on stable chunk IDs |
| A multi-step LangGraph workflow, not one big prompt | Each step gets a focused prompt and output schema, the form fills progressively, and a failed step keeps earlier work |
| Only the writer node changes the record | AI output is validated before anyone sees it, and edits a person confirmed are never overwritten |
| Rules plus AI for missing evidence | Rules flag the same gap the same way every time, and AI adds case-specific requests that it can't mark high priority |
| AI root cause is always "most likely" | EU GMP Chapter 1 §1.4(xiv) allows the most likely cause when the true one can't be shown, and confirmation belongs to a qualified person |
| CAPA follows the ICH Q10 definitions | Corrective and preventive actions both eliminate a cause, so the batch fix is recorded separately as a correction |
| Open high-priority gaps warn instead of blocking | Regulations require documented investigation and quality review, not this specific block, so the QP decides and the gaps stay on record |
| Server-held draft with versioned patches | One source of truth, with live updates, undo and conflict detection |
| Restricted database role, triggers and a hash-chained audit trail | Signed records can't be changed, even by an application bug |

## Limitations
- **AI output varies between runs.** Citations prove that a passage exists, not that it fully supports a sentence, so human review is essential.
- **Scanned PDFs need Tesseract** installed. Without it, they fail gracefully.
- **Not validated** for regulated use. There's no SSO, separation of duties, amendment workflow or printable report.
- **The paid API key is held in memory,** and is lost on restart.

---

*Student project for learning and demonstration. Not for use in real GMP decisions.*
