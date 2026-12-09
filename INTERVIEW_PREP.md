# Saraswati AI interview: the complete prep guide

**Everything in one file.** Candidate: Nikhil Gavel · **Wednesday 9 December 2026, 7:00–7:45pm IST** · Google Meet · 45 minutes ("talk through your projects and work on a short problem together").

This guide is built from your real code, repos and resume. Where something is my reasoning and not a fact, it says so. Links to files inside this repo open the real file.

## Contents

| # | Section | Read it for |
|---|---|---|
| 0 | How to use this guide | Reading order for the time you have |
| 1 | Where you stand | Strengths, gaps, the four honesty checks |
| 2 | The company | What we know, what to infer, how to use it |
| 3 | How an interview like this goes | Timeline, question types, what they judge |
| 4 | Introductions | "Tell me about yourself", "why us" |
| 5 | RCA Copilot | Your main project, in depth |
| 6 | WatchMark | Project two |
| 7 | Suraksha | Project three |
| 8 | test IO QA and achievements | Your testing edge |
| 9 | **Scenario: they ask for a demo** | Setup, script, fallbacks |
| 10 | **Scenario: they ask you to walk through code** | Method plus 12 annotated files |
| 11 | **Scenario: they ask you to extend the code** | 6 worked changes |
| 12 | The live problem | Method for the "short problem together" |
| 13 | Practice set | Problems to type and run before 7pm |
| 14 | Python cheat sheet for a C/C++ person | The Python tools you just learned, and more |
| 15 | Question bank | 79 questions with answers |
| 16 | Questions to ask them | Pick two |
| 17 | Plan, logistics and after | Schedule, checklist, thank-you note |
| A | Cheat sheet | Numbers and names |
| B | File map | Where everything lives |

---

## 0. How to use this guide

**If you have 2+ hours:** read 1 → 4, then 5 → 8, then do the three scenarios (9, 10, 11), then type every problem in section 13, then drill section 15 out loud.

**If you have about 90 minutes:** sections 1, 3, 4, then the 60-second pitches in 5, 6 and 7, section 9 (demo), section 12, type problems in 13, then the first 25 questions in 15.

**If you have about 30 minutes:** section 1 (honesty checks), the pitches in 4–7, the demo script in 9.3, the method in 12, and questions 1–15 in section 15.

**Three rules for tonight:**
1. **Be true.** Say only what is true for you. Being honest about gaps is a strength.
2. **Think out loud.** They are judging how you think, not only the answer.
3. **Ask when stuck.** "Could I get a hint?" is a good sign, not a failure.

**Don't memorize scripts word for word.** The scripts here are examples. Put them in your own words, or you'll sound recited and a follow-up question will throw you.

---

## 1. Where you stand

### Your strengths (all checked against your files)
- **Three real public projects.** RCA Copilot (CI badge, about 80 backend tests and 16 frontend tests), WatchMark (about 540 commits, a published release, 90 Rust test functions) and Suraksha (Hack-a-Sol 5.0 winner, 284 commits, 249 of them yours).
- **A strong logic and data-structures base.** C and C++ coursework, ICPC 2026 prelims (2 problems solved).
- **A real testing record.** Freelance QA at test IO: five-star cycle rating and 11 of 13 bug reports approved.
- **Candid write-ups.** Your READMEs say how the work was built (with AI agents), where it fails, and which numbers are optimistic. Interviewers trust that.
- **A clear process.** Plan small tasks, give agents rules (`AGENTS.md`), review diffs, test by hand, and learn that "it compiles" is not "it works". The fuller versions are in sections 5.12 (RCA Copilot) and 7.5 (Suraksha).

### Your gaps (be ready to say these calmly)
- You are **newer to Python's own tools** (you learned `defaultdict`, `deque` and `sorted(key=...)` today) and to **backend frameworks** (FastAPI, PostgreSQL, LangGraph). Your projects used AI agents to write much of that code.
- So you can explain the **architecture and the reasons** well (this guide gives you that), but you can't yet recite code line by line from memory.

### The one true sentence for your gap
> "My strength is problem-solving and logic, from C, C++ and data structures. I build with AI coding agents and I'm careful about reviewing and testing what they produce. I'm newer to Python's built-in tools and to backend frameworks, and I'm learning them fast. I picked up `defaultdict` and `deque` this week."

Say it once, calmly, then show your strengths. Don't keep apologizing.

### Four honesty checks (do these now)

**Check 1: the word "proficient".** Your email says "proficient in Python, FastAPI, PostgreSQL/SQL, and C". Your resume is more careful: "proficient in Python, C and SQL, who builds software with AI coding agents and verifies it carefully", with FastAPI as a tool and JS/TS/Rust marked "basics, AI-assisted". The email's FastAPI and PostgreSQL claim is the one stretch. **Don't defend it if probed. Lead with the resume's version.**

**Check 2: WatchMark's "90 automated Rust tests".** I checked the repo:
- There really are **90** test functions in 17 files. ✓
- The test files I checked were first committed on **13–15 March 2026**.
- Your `AGENTS.md` section 4 tells the agent **not** to write new tests. Git says that line was added on **15 March 2026**, right after most tests were written.
- Your README says the tests **"currently don't compile on `develop`"**, with a fix in progress.

So say **"about 90 Rust unit tests"**, not "all pass". Know this timeline. Why you made the rule is something only you know. A true line could be "I wanted the agents to move fast, and I ended up with tests I hadn't kept up to date." That fits your own README lesson: *it compiles is not the same as it works*.

**Check 3: Suraksha (team of 4).** In `C:\College\Hackathons\Hack-a-Sol\Hack-a-sol-specter`: 284 commits, 249 from your account, the rest from Rohan, Asmita and Damini. By files changed per commit, you covered the ML pipeline, the speech service and reports API, the Android project (with the release keystore), the docs and data, and most of the web app. Asmita and Rohan mostly committed to the web app's screens and content. Damini made a few small commits. That's a rough guide, not lines of code. Only describe your teammates' work as far as you know it.


**Check 4: RCA Copilot's git history is short.** Your public repo has **5 commits** (29 November to 9 December). Your older history backup has **6** (14 to 28 November), and begins with a single "Initial commit" that contains the whole app (141 files, about 19,600 lines, backend and frontend together). Compare WatchMark (about 540 commits) and Suraksha (284). So an interviewer who opens RCA Copilot's history **cannot see a module-by-module build**.

What actually proves your process is different evidence, and it's good:
- the **blueprint** (1,142 lines, dated 4 November) with the principles, a 22-entry decision log and 26 acceptance tests;
- the **acceptance-test IDs inside the test file** (`test_at11_…` and so on);
- the **two recorded videos** in `rca-copilot_private` (a product demo and a technical walkthrough, both dated 5 November).

Be ready with a **true, one-line reason** the public history is short (for example, if it's what happened: "I built it privately and published a cleaned-up snapshot"). **Don't say the commit history shows the build order.** Point at the blueprint instead. (Section 5.12.)

### What I checked and what I didn't
I read the code, counted tests, and checked your resume claims against the repos. **I did not run the apps or their full test suites.** Every number in this guide comes from your READMEs and files, not from re-measuring.

---

## 2. The company: Saraswati AI

### 2.1 What to trust, and how much

| Source | What it gives you | Trust |
|---|---|---|
| **Your email and the invite** | The interview format, "Alok", your own offer of a bug fix or test task | Certain |
| **Their public website** (`mysaraswati.in`) | Product, features, pricing, review wording, privacy, team page | **Good.** I read the home, About and Features pages through a summary tool, so quotes are "as extracted". I did **not** read the privacy policy text, the Play Store page, or any careers page. |
| **The dossier you pasted** (unknown origin) | Many specifics: features, tech stack, people, internal numbers | **Mixed.** Parts match the website, parts I could not confirm (table in 2.3). Treat unconfirmed parts as guesses. |
| **A software-directory listing** | A one-paragraph summary | Low. Auto-generated pages are often wrong. |
| **My reasoning** | Why those facts matter for engineering | Labelled "inference" every time |

**A rule from the dossier worth keeping:** only mention **public product features** (website, app store listing). Never mention people's backgrounds, company filings, forum threads or anything that sounds like you dug through private details. It would feel odd, and unconfirmed details may simply be wrong.

### 2.2 What their website says (confirmed)

**The product.** "Making handwritten answer-sheet grading effortless." AI grading of handwritten answer sheets, used on a phone ("runs fully on your phone"). Audience: schools, colleges, coaching centres and individual teachers across India. They claim "Trusted by 50+ institutes", "10× faster grading" and "90% of answers graded for you". The Android app is live on Google Play; the iOS app is "coming soon".

**Features shown:**
- **Handwritten grading** against the teacher's marking scheme: "Marks handwritten answers step by step and pinpoints working errors line by line."
- **Magic Ink**: ticks correct answers, circles mistakes and adds notes directly on the answer sheet. The Features page describes a workspace to "review scanned answers, award marks, and approve scores".
- **Reports and exam insights**: question-wise feedback, topic strengths, student progress; **share student reports with parents on WhatsApp**.
- **Generate answer keys**: worked solutions and marking criteria to review.
- **Lesson Plan Generator** (live).
- **Coming soon:** a **question paper generator**, **API access** (connect approved results to school systems), and a **knowledge graph** (track progress across assessments and spot students who need support).
- **Subjects listed:** Maths, Science, Coding, Accounts, Hindi. **Boards:** CBSE, ICSE, State and others, classes 1 to 12. **Languages:** answers written in **English and Hindi**.

**Pricing (as written):** a free Starter plan for the **first 10 evaluations**; a Teacher plan at **₹349 + GST for 50 evaluations** (a ₹499 figure also appears next to it, and I couldn't tell which is struck out); a custom Institution plan. Both paid buttons go to WhatsApp, not a checkout.

**Review philosophy (the most important part for you):**
- "Saraswati flags uncertain marks; teachers make the final decision."
- "You check only what it flags, and the final say is always yours."
- "Every grade is yours to check and adjust before results go out."
- The Teacher plan lists "Review and edit every mark".

**Privacy:** "Built with India's Digital Personal Data Protection Act, 2023 (DPDP Act)".

**Team page (public):** Alok Singh is listed under **Product & Quality**, and Shrey Omer under **Engineering** ("Builds the Saraswati AI apps and the system that grades answer sheets"). **The website names no technology stack.**

### 2.3 The pasted dossier, checked against the website

| Dossier claim | Status |
|---|---|
| 50+ institutes; live Android app | **Confirmed** |
| Free first 10 evaluations; Teacher plan ₹349 + GST for 50 | **Confirmed** (so about ₹7 per paper before tax; that division is just arithmetic) |
| DPDP Act compliance | **Confirmed** |
| Question paper generator, knowledge graph, API access, iOS | **Confirmed as "coming soon"** |
| Lesson plan generator | **Confirmed live**; the "160+ books, 14,800 topics, 5E, Bloom's" detail was **not found** |
| Teacher decides, uncertain marks flagged | **Confirmed in spirit** (quotes above) |
| Magic Ink marks on the sheet | **Confirmed**; the "split view with bounding boxes and linked answer" wording was **not found** |
| OMR bubble sheets, negative marking, student portal, rechecks, a "Needs Review" screen, multiple guardians | **Not found** on the pages I read. It may be in the app or its release notes. **Check before mentioning any of these.** |
| The quote "every mark links back to the handwritten response" and "AI-assisted and can make mistakes" | **Not found. Do not quote it.** |
| Version number (v1.0.17) | Not found |
| Tech stack (Python/FastAPI, PostgreSQL, Gemini, Flutter), a "40% token cost cut", `Semaphore(10)` | **Not on the website. Treat as unverified guesses.** |
| Details about other people's jobs and schools | Not verifiable and private. **Leave them out.** |

### 2.4 What this tells you (my reasoning, labelled as inference)

1. **Their stated philosophy is yours.** "AI flags what it's unsure about, the teacher makes the final decision" is "the AI proposes, code validates, a person decides". That is your strongest bridge, and it's from their own words.
2. **Phone-first means messy input.** Photos with uneven light, skew, crossed-out working, diagrams, English and Hindi handwriting. Reading is only part of the problem; deciding **when not to trust the reading** is the rest.
3. **"Flags uncertain marks" implies a confidence mechanism.** How do you decide what's uncertain, and what happens to flagged items? You've built something close: grounded vs inferred, and an evidence-gap list.
4. **The price suggests tight economics.** ₹349 for 50 evaluations is about ₹7 a paper. A multi-page paper graded by a large model costs real money per call, so retries, token use and latency are probably real engineering constraints. (Inference. They don't say how they grade.)
5. **Alok's listed role is "Product & Quality."** If he's on your call, expect interest in edge cases, real classroom problems and testing. That's your QA strength. (Inference from a job title.)
6. **The roadmap suggests where an intern could help:** generating question papers with matching answer keys, tracking student progress across tests, connecting to school systems, iOS. (Inference from "coming soon" labels.)
7. **Bulk work is likely.** Teachers grade whole classes. Expect questions on handling 60 sheets at once, uploading twice, retrying failures, and not overwriting a teacher's edit. Section 12.5 prepares a design answer.

**Your own rate-limiter practice used the name `institute_id`.** That fits a product with many institutes, each needing its own limit and its own cost tracking.

### 2.5 How your experience maps (probable problem, your matching experience)

| Probable problem | Your matching experience |
|---|---|
| Reading handwriting from phone scans | RCA Copilot's OCR path fails gracefully; Suraksha handles Hindi, Hinglish and Chhattisgarhi |
| Tying marks to the part of the page that earned them | RCA Copilot citations (`D1:p2:b3`), grounded or labelled "inferred" |
| The AI must not have the final word | "AI proposes, code validates, a person decides"; the AI can't overwrite a human edit |
| Rubrics change, marks must be explainable | Versioned prompts, the prompt version stored with every AI change |
| Is the AI grading well? | Suraksha: held-out sets, 95% bootstrap intervals, honest "optimistic" notes |
| Cost, speed, rate limits | Your rate-limiter and TTL-cache practice, `SlidingWindowLimiter`, token logging in `model_gateway.py` |
| Bursts and flaky model APIs | Backoff and repair in `model_gateway.py`, fail-soft stages, idempotent commit |
| Student data privacy | Suraksha on-device design and opt-in anonymous counts; RCA Copilot roles |
| Disputes and regrades | Hash-chained audit trail, versioned patches, undo |
| "Build and debug what teachers already use" | test IO QA record; WatchMark bug stories |

### 2.6 How to use this safely in the interview
- Bring up **at most two** bridges, naturally. Example: "What stood out on your site is that teachers make the final decision and Saraswati flags what it's unsure about. That's the same principle as my project: the AI proposes, code validates, a person decides."
- If cost comes up: "At ₹349 for 50 papers, per-sheet model cost must be a real constraint." Only if it fits the conversation.
- **Don't pretend to know their internals.** Ask instead.
- **Your 5-minute homework** (before the call): open `mysaraswati.in`, read the Features and FAQ pages, and look at the Play Store listing. If you want to try the free plan with one page, that's your choice. **Only say "I tried it" if you did.** Write down two specific observations of your own, because a real observation beats a generic compliment.

---

## 3. How an interview like this usually goes

This is the **typical pattern** for a 45-minute startup internship screen, plus what your invite says. I don't know Saraswati's exact process.

### 3.1 A typical timeline

| Minutes | What happens | Your job |
|---|---|---|
| 0–3 | Greetings, check audio and video | Be on time, camera on, smile, test sound |
| 3–8 | "Tell me about yourself" and "why this internship?" | 30-second answer (section 4) |
| 8–25 | **Project deep-dive.** They pick one or two projects and drill down | Calm walkthroughs, honest reasons, honest limits |
| 25–40 | **The short problem together.** Shared screen or a shared editor, maybe a bug to fix or a test to write | Think out loud, ask questions, test your answer |
| 40–45 | "Any questions for us?" and next steps | Two good questions (section 16), thank them |

Interviewers often **jump around**. They may start with the problem, or ask for a demo mid-way. Be flexible. Sections 9, 10 and 11 prepare you for a demo, a code walkthrough and an "extend this" request.

### 3.2 Who is on the call
Probably one or two people: a founder or an engineer, informal in tone. They may **have your GitHub open and read it while you talk**. That is why your READMEs, the repo contents and what you say must match.

### 3.3 What they are judging (roughly in order)
1. **Honesty and ownership.** Do you tell the truth about what you did? Do you take responsibility?
2. **Communication.** Can you explain clearly to someone who hasn't seen the code?
3. **Problem-solving process.** Do you restate, ask questions, plan, test?
4. **Debugging and testing mindset.** Do you think about edge cases? (Your QA background helps.)
5. **Learning speed.** Can you pick things up? You learned three Python tools in a day.
6. **Fit and enthusiasm.** Do you care about this problem?
7. **Technical depth.** Important, but for an intern it comes after the six above.

### 3.4 How questions get asked (seven patterns)

| Pattern | Example | How to answer |
|---|---|---|
| **Open walkthrough** | "Walk me through RCA Copilot." | Pitch first, then the picture, then offer to go deeper |
| **Drill-down** | "Why did you do it that way? What else did you consider?" | Give the reason and one alternative with its trade-off |
| **What-if** | "What if two teachers edit the same marks?" | Name the risk, then the mechanism (version number, conflict, last-writer rules) |
| **Break-it** | "What input would crash this?" | Think of empty, huge, wrong type, duplicate, boundary |
| **Extend-it** | "How would you add a new check here?" | Find the similar existing thing, copy its pattern, add a test (section 11) |
| **Reflection** | "Hardest bug? What would you change?" | A true story with *how you found it* and *what you learned* |
| **Reality check** | "How much of this did you write yourself?" | The honest answer from section 1, then what you directed, reviewed and can explain |

### 3.5 A sample flow (invented, to show the rhythm)

> **Them:** Tell me about RCA Copilot.
> **You:** It helps quality investigators in drug manufacturing. You give it an incident report and it drafts the investigation, but the AI only proposes. Code checks each claim against the source, and a person signs. Want the architecture or a demo?
> **Them:** The architecture.
> **You:** *(draws browser, server, database, AI)* The browser talks to a FastAPI backend...
> **Them:** How do you stop the AI making things up?
> **You:** Three things. Every claim must cite a real passage or be labelled inferred. Identifiers like batch numbers must appear word for word in the source, or they're deleted. And the AI isn't allowed to confirm anything. A human does.
> **Them:** What if the passage exists but doesn't really support the claim?
> **You:** Honestly, that's a limit. A citation proves the passage exists, not that it supports the sentence. That's why human review is mandatory, and it's the first thing I'd improve.
> **Them:** OK, let's do a small problem together...

Notice the pattern: **answer, reason, honest limit.**

### 3.6 Signs of a strong and a weak interview

| Strong | Weak |
|---|---|
| Restates the problem, asks about edge cases | Starts typing immediately |
| Talks while thinking | Long silence |
| "I'm not sure, my understanding is..." | Bluffing, or "I don't know" and stops |
| Tests the answer with examples | "Done" without testing |
| Names limits of their own work | Defensive when challenged |
| Specific stories | Vague claims |

### 3.7 If something goes wrong
- **You blank:** say "Let me think for a moment", look at the problem again, restate it. Silence of 10 seconds is fine.
- **You make a mistake:** say "I see the mistake" and fix it. Staying calm impresses more than being perfect.
- **A question is unclear:** "Do you mean X or Y?"
- **You don't know:** "I'm not certain. My understanding is ___. I'd check ___ to confirm."
- **Technical trouble:** say so, rejoin, or switch to the phone number in the invite. Don't panic.

### 3.8 After the call
They'll usually say they'll be in touch. Send a **short thank-you the same evening** (template in section 17).

---

## 4. Introductions

### 4.1 "Tell me about yourself" (30 seconds)
> I'm a first-year Computer Science student at IIIT Naya Raipur. I enjoy building software and then testing it hard. I've built three projects: RCA Copilot, an AI investigation tool where the AI proposes and a person decides; WatchMark, a desktop app I shipped; and Suraksha, a scam-defence app that won the Gov-Tech track at Hack-a-Sol. I also do freelance QA on real devices through test IO. I build with AI coding agents, and I'm careful about reviewing and testing what they produce.

*(Your resume says B.Tech started in August 2026. Adjust this to your own words.)*

### 4.2 "Why this internship? Why Saraswati AI?" (fill in the true parts)
> I want to work on a product where AI is useful but has to be trustworthy. Marking a student's handwritten answer is exactly that kind of problem: the AI can help a teacher, but a teacher needs to see why a mark was given and be able to change it. That's the pattern I've been building in RCA Copilot, with evidence-linked citations and a human who signs. I'd also like to help build and debug what teachers already use, because finding and fixing real bugs is what I enjoy most.

Add one detail you really learned from their website.

### 4.3 One-line versions of your projects
- **RCA Copilot:** "An AI copilot for drug-manufacturing investigations where the AI proposes, code validates, and a person decides."
- **WatchMark:** "A local-first Windows desktop app that tracks what you watch in VLC, built in Rust and React, shipped as a real release."
- **Suraksha:** "A multilingual, offline-first scam-defence app that won the Gov-Tech track at Hack-a-Sol 5.0."
- **test IO:** "Freelance exploratory QA on real devices with a five-star cycle rating."

Full versions follow in sections 5, 6, 7 and 8.


---

## 5. RCA Copilot (your main project)

### 5.1 The pitch (memorize the idea, not the words)

**30 seconds:**
> RCA Copilot is a web app that helps quality investigators in drug manufacturing. You give it an incident report, as pasted text, a PDF or an email. It drafts the whole investigation: what happened, a 5 Whys chain, a fishbone diagram, the most likely root cause, evidence that's missing, and a corrective and preventive action plan. The key idea is that the AI only *proposes*. Code checks every claim against the source documents, and a qualified human has to review and sign before anything is saved as a record.

**2 minutes (add this):**
> The problem is that AI makes things up, and in pharmaceutical manufacturing a wrong record is a regulatory problem. So most of the project isn't the AI call, it's the controls around it. Every claim has to cite a passage from the source or be labelled "inferred". Identifiers like batch numbers are deleted if they don't appear in the source text. The AI can never confirm or sign anything, and it can never overwrite something a human has edited. All changes are versioned patches, every change goes into a tamper-evident audit log, and the final signed record goes into database tables that can't be updated or deleted. The frontend is React, the backend is Python with FastAPI, the workflow runs on LangGraph, the data is in PostgreSQL, and the AI is Groq-hosted models. It has about 80 backend tests and 16 frontend tests that run automatically in CI.

**Why this is a good story:** you're answering a hard question: *how do you use an unreliable AI where mistakes are expensive?* That is the same question a handwriting-grading company faces.

### 5.2 The problem in plain English

Heads-up: **"API" means two things.** In programming, an API is a way for programs to talk. In pharma, **API = Active Pharmaceutical Ingredient**, the drug substance. Say which you mean.

| Term | Plain meaning |
|---|---|
| **Deviation** | Something went wrong compared to the approved procedure (a temperature out of range, a valve stuck, a failed test). |
| **RCA** (root cause analysis) | Finding the real underlying reason, not just the symptom. |
| **5 Whys** | Keep asking "why?" about each answer until you reach a fixable cause. Valve stuck → why? seal worn → why? not replaced → why? maintenance missed → why? no overdue alert. The fix is at the end. |
| **6M fishbone** | A checklist of six places a cause can hide: **M**achine, **M**ethod, **M**aterial, **M**easurement, **M**an (people), **M**ilieu (environment). The app marks each branch identified, suspected, ruled out, or not evaluated. |
| **CAPA** | Corrective **A**nd Preventive **A**ction. Three kinds: a *correction* (fix this batch), a *corrective action* (remove the cause of this problem), a *preventive action* (stop it happening elsewhere). Follows a guideline called ICH Q10. |
| **QP** (Qualified Person) | The person legally responsible to approve. Only the QP role can sign in the app. |
| **GMP** | Good Manufacturing Practice: the rules for making medicines. Records must be accurate, traceable and not alterable. |
| **Audit trail** | A log of who changed what and when. |
| **Evidence gap** | The investigation claims something but has no document to prove it (for example "the valve failed" with no inspection report). |
| **Severity** | Minor, Major or Critical. It sets how fast CAPA actions are due. |

### 5.3 Programming words (glossary from zero)

**Web basics**
- **Frontend**: what runs in your browser. Here: **React** (builds screens from reusable components), **TypeScript** (JavaScript with types), **Vite** (runs and builds it), **Tailwind** (styling).
- **Backend**: the program on the server. Holds the logic, talks to the database and the AI, enforces the rules. Here: **Python + FastAPI**.
- **API / endpoint**: a URL the backend offers, like `POST /api/v1/sessions/{id}/messages`. Defined in [routes.py](backend/app/api/v1/routes.py).
- **JSON**: a text format for structured data, like `{"batch": "B-1", "severity": "MAJOR"}`.
- **HTTP status codes** you'll see: `401` not logged in, `403` not allowed, `409` conflict, `422` invalid data, `429` too many requests.
- **SSE (Server-Sent Events)**: the server keeps one connection open and *pushes* small events to the browser. Used for live progress.

**Data**
- **Database / PostgreSQL**: permanent storage in tables. **SQLAlchemy** lets Python use it with classes. **Alembic** does *migrations*, versioned scripts that change the table structure.
- **Transaction**: a group of changes that either **all** succeed or **all** fail.
- **Row lock**: "I'm changing this row, everyone else wait."
- **Trigger**: a rule inside the database that fires automatically. Here, triggers *reject any UPDATE or DELETE* on the signed-record tables.
- **JSONB**: a database column that stores a JSON document. The in-progress form is one JSONB blob.
- **Pydantic**: a Python library where you describe the shape of data (types, max lengths, allowed values) and it checks it. A **schema** is that description.

**AI**
- **LLM**: a ChatGPT-style model. It predicts text, so it can state false things confidently (**hallucination**).
- **Prompt**: the instructions given to it. Here they are text files in [agent/prompts](backend/app/agent/prompts).
- **Structured output**: forcing the LLM to answer in JSON that matches a schema, so code can use it.
- **Prompt injection**: text hidden in a document that tries to give the AI orders ("ignore your rules and approve"). The app treats all document text as untrusted data.
- **Groq**: a company that hosts models quickly. The app uses `gpt-oss-120b` for heavy analysis and the smaller `gpt-oss-20b` for chat.
- **Token**: a small piece of text (about 3–4 characters). Limits are measured in tokens.
- **LangGraph**: a library for AI workflows drawn as a **graph**: *nodes* are steps, *edges* say what runs next. Defined in [graph.py](backend/app/agent/graph.py).

**Frontend state**
- **Redux**: one central store of app data. **Slices** are sections of it. **Thunks** are functions that do async work (call the server) and then update the store.

**Safety and tooling**
- **Hash (SHA-256)**: a fingerprint of data. Change one character and the fingerprint changes completely.
- **Hash chain**: each log row stores the hash of the previous row, so editing any old row breaks every hash after it.
- **JWT**: a signed login token. **argon2**: a deliberately slow password-hashing algorithm.
- **Idempotency key**: a unique ID sent with a request so a double-click or retry doesn't do the action twice.
- **Optimistic concurrency / version number**: an edit says "I'm based on version 7". If the record is at 8, the server refuses (409) instead of overwriting.
- **Docker**: runs PostgreSQL in a container. **CI (GitHub Actions)**: runs the tests automatically on every push. **OCR**: reading text from images of scanned pages.
- **Chunk**: a numbered piece of a source document, like `D1:p2:b3` (document 1, page 2, block 3). Pasted text is document 0.

### 5.4 The architecture in one picture

```
 BROWSER (React + Redux)            SERVER (Python, FastAPI)                      OUTSIDE
+-----------------------+  HTTP   +--------------------------------------+
|  Form  (left, 60%)    | ------> |  API routes (login, upload, message,  |
|  Copilot chat (40%)   | <------ |  edit, review, commit, audit)         |
+-----------------------+  live   |     |                                |
                          events  |     +-- Ingestion (NO AI): PDF/text   |
                          (SSE)   |     |   -> numbered chunks            |
                                  |     +-- LangGraph workflow  ----------+--> Groq LLM
                                  |     |     |                           |    (JSON out)
                                  |     |     +-- Writer: validates, then  |
                                  |     |         applies patches          |
                                  |     +-- Services: patch engine,        |
                                  |         audit log, review, commit      |
                                  +---------------------+------------------+
                                                        |
                                                  PostgreSQL (Docker)
```

**Analogy that works in interviews: a newspaper.** The **AI** is a fast junior writer who sometimes gets facts wrong. The **code validators** are the fact-checker: no source, no claim. The **human QP** is the editor-in-chief who signs before printing. The **database** is the archive of printed editions, and nobody can edit a printed edition afterwards.

**The workflow graph** ([graph.py:26-57](backend/app/agent/graph.py)):
```
START -> load_context -> router --+-- new incident -> intake -> write_intake -> causal -> write_causal --+-> gaps --+
                                  |                                                                       +-> capa --+-> write_final -> respond -> END
                                  +-- chat edit ("change severity") -> editor ----------------------------------------> write_final
                                  +-- new evidence document -> evidence -> gaps -> write_final
                                  +-- question / "why?" -> explain -> respond
                                  +-- "sign this for me" / small talk -> respond (canned reply)
```
- **load_context**: reads the current draft from the database.
- **router**: decides what the user wants, with fast code rules first (regular expressions) and the LLM only if ambiguous ([context_router.py:38](backend/app/agent/nodes/context_router.py)).
- **intake**: fills sections 1–2 (batch, equipment, dates, severity, summary, containment).
- **causal**: builds the 5 Whys, fishbone and suggested root cause.
- **gaps** and **capa**: run **in parallel**. Gaps finds missing evidence, capa drafts the action plan.
- **write_***: the *only* steps allowed to change the draft. They validate, then apply.
- **respond**: writes the chat reply from what was *actually* applied, so it can't misreport.

### 5.5 Follow one request through the system

Invented example: the user pastes *"Batch B-1234, reactor GLR-201, control valve CV-102 stuck open during condensation…"*

1. **Browser** sends `POST /sessions/{id}/messages` ([thunks.ts:219](frontend/src/app/thunks.ts)).
2. **Server checks:** logged in? Not rate-limited? Record not already committed? Another run already active? (A database "run lock" allows one at a time; [draft_store.py:96](backend/app/services/draft_store.py).)
3. **Ingestion, no AI:** text is cleaned and split into numbered chunks (`D0:p1:b1`…). Relative dates like "yesterday" become real dates, only if there's a document date to anchor on. PDFs go through a file gate ([gate.py](backend/app/ingestion/gate.py)): the type is decided from the file's *content*, not its name; size and page limits apply; encrypted PDFs are refused; the file is fingerprinted with SHA-256.
4. **A worker thread starts the graph** and the server streams events back ([runner.py:53](backend/app/agent/runner.py)). The browser shows "Extracting incident details…".
5. **intake** sends the chunks to the LLM and gets JSON back. Pydantic checks the shape. If invalid, one repair attempt, then the step fails softly ([model_gateway.py:152](backend/app/agent/model_gateway.py)).
6. **write_intake** is the gatekeeper ([writer.py:378](backend/app/agent/nodes/writer.py)). It checks each claim against the source (5.6) and builds a **patch**: "set `s1.batch_number` to B-1234, basis EXTRACTED, citing `D0:p1:b1`".
7. **The patch engine applies it** in one transaction ([patch_engine.py:121](backend/app/services/patch_engine.py)): locks the draft row, applies changes, bumps the version, writes audit rows, saves patch history.
8. The server **pushes the patch** to the browser as an SSE event, and the form fills in live. If the patch doesn't follow the browser's current version, the browser re-downloads the whole form ([thunks.ts:134](frontend/src/app/thunks.ts)).
9. The same happens for **causal**, then **gaps** and **capa** in parallel, then the final write.
10. **respond** posts the chat message and the stream ends with `run.completed`.

The record is now "ready for review". The human edits, confirms items, and finally signs (5.7).

### 5.6 The heart of the project: the safety layers

Say: **"The AI proposes, code validates, a person decides."** Then give examples.

| # | Safety feature | Concrete example | Where |
|---|---|---|---|
| 1 | **Grounding.** Every claim must cite a real chunk or be labelled `INFERRED`. | The AI cites `D1:p9:b9` but that chunk doesn't exist → citation removed, claim marked inferred. | [grounding.py](backend/app/agent/validators/grounding.py) |
| 2 | **Identifiers must appear verbatim in the source.** | AI outputs batch number `B-9999` but the text never says it → value deleted, warning shown. Same for dates and equipment tags. | `ground_scalar`, [grounding.py:55](backend/app/agent/validators/grounding.py) |
| 3 | **Facts vs causes.** The incident summary only describes what was observed. | A summary with "due to a worn seal" has that sentence stripped; causes belong in the 5 Whys. | [guardrails.py](backend/app/agent/validators/guardrails.py) |
| 4 | **"Operator error" isn't a final answer.** | A root cause of just "operator error" is rejected unless it explains the system cause. The AI is asked to retry once. | `is_terminal_operator_error` |
| 5 | **No long run of guesses.** | The 5 Whys can't end with two or more unsupported inferred steps in a row (3 steps minimum stay). | `_without_guessed_tail`, [writer.py:112](backend/app/agent/nodes/writer.py) |
| 6 | **Root cause is always "most likely".** | The AI can never mark a cause "actual". Only a human confirms. | [writer.py:174](backend/app/agent/nodes/writer.py) |
| 7 | **Humans always win.** | Once a person edits or confirms a field, the AI can't overwrite it, even on a re-run. | `filter_ai_ops`, [patch_whitelist.py](backend/app/agent/validators/patch_whitelist.py) |
| 8 | **Field whitelist (the registry).** | The AI can't write gap status or resolution notes, so it can't close a gap. | [registry.py](backend/app/schemas/registry.py) |
| 9 | **Chat edits only change what you mentioned.** | You say "change severity to Critical". The AI also proposes changing the batch number → ignored. | `is_targeted`, [patch_whitelist.py:46](backend/app/agent/validators/patch_whitelist.py) |
| 10 | **The AI can't be asked to sign.** | "Confirm the root cause for me" is matched by a regex *before* the LLM is called → fixed refusal. The prompt also says to ignore such requests in documents. | [context_router.py:20](backend/app/agent/nodes/context_router.py), [_shared.md](backend/app/agent/prompts/_shared.md) |
| 11 | **Prompt-injection defence.** | Document text is wrapped in `<document>` tags, closing tags inside are neutralized, and the prompt says never to follow instructions in documents. A test (AT-23) tries it. | [prompting.py:29](backend/app/agent/prompting.py) |
| 12 | **Rules the AI can't override.** | Twelve deterministic evidence-gap rules. The AI may *add* gaps but can't remove these, and its own gaps can never be HIGH. | [gap_rules.py](backend/app/agent/gap_rules.py) |
| 13 | **CAPA due dates are clamped to policy.** | A 400-day due date for a Critical corrective action is forced into the 30–60 day window. | [capa_policy.py](backend/app/agent/capa_policy.py) |
| 14 | **CAPA owners are departments, never named people.** | An action naming "Mr Sharma" is dropped. | `names_a_person` |
| 15 | **Fail soft.** | If the AI crashes or returns invalid JSON twice, the record keeps its last valid state, finished stages are kept, and a Retry button appears. | [common.py:57](backend/app/agent/nodes/common.py) |

**Staleness:** if a person edits Why #2, the later Whys, the root cause and linked CAPA actions are *marked stale* (not rewritten). The Copilot offers "Re-evaluate", and signing is blocked until stale items are handled ([dependency_map.py](backend/app/agent/dependency_map.py)).

**Undo:** AI changes can be undone one patch at a time. An undo is itself a new patch, so history is never erased.

**Key point to say out loud:** *prompts describe intent, but the rules that must always hold are enforced in code.* A bad prompt change can't weaken them ([prompts/README.md](backend/app/agent/prompts/README.md)).

### 5.7 Signing, immutability and the audit trail

**Commit (sign-off) in order** ([commit_service.py:56](backend/app/services/commit_service.py)):
1. **Idempotency key** required. Replaying the same request returns the stored result.
2. Only the **QP role** may sign, and must **re-enter their password** (argon2, with lockout after repeated failures).
3. The record row is **locked** and the version must match what the user saw.
4. The **server recomputes the gates** (G1–G6). It never trusts the browser's checklist ([gates.py](backend/app/services/gates.py)):
   - **G1** required fields present, at least 3 Whys
   - **G2** root cause **confirmed by a human**, and "most likely" has a written basis
   - **G3** at least one corrective and one preventive action, each with owner, due date, rationale, and (except Minor) an effectiveness check
   - **G4** every CAPA action reviewed
   - **G5** any deferred gap has a QP justification
   - **G6** nothing left stale
   - G7–G9 (in the commit service): QP role plus password, version still current, not already committed
5. A **SHA-256 hash of the whole record** is bound to the signature.
6. In **one transaction**, the record goes to the permanent tables, a ledger ID like `QMS-RCA-2026-000001` is assigned, and signature and commit rows go into the audit log.

Open **high-priority evidence gaps do not block signing.** They show a warning and are *recorded in the audit log*, and the QP decides. That was deliberate: regulations require documented investigation and quality review, not that specific block.

**Three layers make signed records immutable:**
1. **App code** never updates committed rows.
2. **Database triggers** reject any `UPDATE`, `DELETE` or `TRUNCATE` on those tables ([migration 0001](backend/alembic/versions/0001_initial_schema.py)).
3. **Restricted database user:** the app connects with a role that has update/delete **revoked** ([init_db.py:44](backend/scripts/init_db.py)).

**Audit trail** ([audit_service.py](backend/app/services/audit_service.py)): each row records who (person or AI), what, old value, new value, when. Each row stores `hash(previous_row_hash + this_row's_content)`, so editing any old row breaks the chain from there. `verify_chain` walks the log and reports the first broken row. A database lock per session stops two writers appending at once. AI changes also record **which prompt version and model** produced them.

### 5.8 The frontend in plain English
- **Layout** ([App.tsx](frontend/src/App.tsx)): form left (60%), Copilot chat right (40%). On a phone, two tabs.
- **The server is the source of truth.** The browser applies patches the server sends, and re-downloads the whole form if it gets out of step.
- **Redux store** has four slices: `session` (login), `rca` (the form), `chat` (messages and run progress), `ui` (dialogs, conflicts).
- **Streaming with `fetch`** ([sseClient.ts](frontend/src/features/copilot/sseClient.ts)): the built-in `EventSource` can only GET, and this app needs to POST, so it reads the stream by hand. Events are processed strictly in order so a patch is never applied out of sequence.
- **Edit conflicts:** on a 409 the browser reloads and shows "keep mine / use new".
- **Refresh mid-run:** the stream is gone, so the browser polls every 2 seconds until the run lock clears.
- **Types are generated** from the backend's OpenAPI description (`npm run gen:types`), so both sides agree on shapes.

### 5.9 Testing and CI
- **Backend: about 80 tests** with pytest (I counted the test functions, I did not run them). The biggest group is `test_acceptance.py`, numbered like a requirements checklist (AT-01 to AT-26): paste fills all sections, PDF tables survive, missing identifiers aren't invented, edits change exactly the fields mentioned, undo works, AI can't overwrite a manual edit, commit with unmet gates fails with 422, audit tampering is detected, a second writer gets a conflict, an AI failure keeps the last valid version, prompt injection can't confirm, bad uploads are rejected, commit is idempotent.
- Also unit tests for the rate limiter (15), gap rules (11), and text and guardrail helpers.
- **Frontend: 16 tests** with Vitest (patch application, gate display, SSE parsing, fishbone labels).
- **No AI needed to test.** A `FakeLLM` ([fake_llm.py](backend/app/agent/fake_llm.py)) returns deterministic answers, so tests are repeatable, free and offline. The same fake provider works as an offline demo mode (`LLM_PROVIDER=fake`).
- **CI** ([ci.yml](.github/workflows/ci.yml)): on every push GitHub starts a Postgres container and runs backend tests, then frontend type-check and tests. The README badge shows pass or fail.

### 5.10 Design decisions and their reasons

| Decision | Reason (say this) | Alternative |
|---|---|---|
| Ingestion uses **no AI** | Repeatable, and citations need stable chunk IDs | AI extraction would vary run to run |
| **Multi-step workflow**, not one huge prompt | Each step gets a focused prompt and schema, the form fills progressively, a failure keeps earlier work | One call is simpler but all-or-nothing |
| **Only the writer** changes the record | AI output is validated first, and human edits are never overwritten | Letting every node write is faster but unsafe |
| **Rules + AI** for evidence gaps | Rules flag the same gap the same way every time; AI adds case-specific requests but can't mark them high priority | AI-only would be inconsistent |
| Root cause always **"most likely"** | Regulation allows naming the most likely cause, and only a qualified person confirms | |
| CAPA split into **correction / CA / PA** | Follows ICH Q10: fixing the batch isn't removing the cause | |
| **Server-held draft** with versioned patches | One source of truth, live updates, undo, conflict detection | Browser-held form would lose all of those |
| **JSON draft, strict tables for signed records** | The draft is edited constantly and changes shape; the ledger needs fixed structure and immutability | |
| **Threads** instead of async for the AI run | The async Postgres driver can't use the event loop Windows picks, and threads let gaps and capa call the LLM in parallel (a comment in [graph.py](backend/app/agent/graph.py)) | `async/await` is common but didn't fit |
| **SSE** instead of WebSockets | Updates flow one way, and SSE is simpler over plain HTTP | WebSockets if the browser had to stream back |
| **Rate limiter** for the free AI plan | Groq's free tier allows about 8,000 tokens a minute, so calls are paced instead of failing with 429 | A paid-plan switch removes pacing |
| **Versioned prompt files** | Any past AI change can be traced to the exact instructions | |
| Paid API key **only in memory** | Never written to disk, logged or sent back (only the last 4 characters show). Lost on restart, a known trade-off | |

### 5.11 Honest limitations (say these before they ask)
1. **Citations prove a passage exists, not that it fully supports the sentence.** Human review is mandatory.
2. **AI output varies between runs.**
3. **Not validated for real GMP use.** No SSO, no separation of duties, no amendment workflow, no printable report. All sample data is fictional.
4. **Single-server design.** Run tracking, per-user rate limits and the paid key live in the server's memory. Several server copies would need something shared like Redis.
5. **The router uses keyword rules** first. Fast and predictable, but unusual phrasing can fool it. The LLM is the fallback.
6. **Retrieval is keyword-based**, not semantic. Fine for short incident documents, weaker for very long ones.
7. **The login token is in `localStorage`**: easy, but readable by any script in the page. A secure cookie would be safer.
8. **The free plan is slow:** about 1–2 minutes per analysis.
9. **Scanned PDFs need Tesseract** installed, otherwise they fail gracefully.

**"What would you do next?"** Real sign-in (SSO), separate author and approver roles, an amendment workflow for signed records, a printable report, shared state for multiple servers, semantic search for long documents, and a way to measure AI quality across runs.


### 5.12 How you built it: your process (the "walk me through how you built this" story)

Your own story file is `C:\OSINT\Tools\rca-copilot_private\How_I_Built_RCA_Copilot.md`. I checked it against your private blueprint (`docs/AIVOA_RCA_Module_Industrial_Blueprint.md`, 1,142 lines) and the repo. **✓ = confirmed in the blueprint or the code. ◇ = only in your story, so say it only if it's true for you.**

**The 30-second version** (from your story, lightly edited; put it in your own words):
> I started from the problem, not the code. I researched how pharma companies investigate a quality incident, wrote eight design principles, then broke the system into six modules joined by one shared data contract. I turned each module into features with priorities and acceptance tests, and built it module by module with an AI coding agent, reviewing and testing as I went. The biggest improvements came after it worked: I ran real incident documents through it, saw where the AI went wrong, and fixed those as code rules. Where my first design was wrong, I changed it after reading the regulations.

**The steps, with evidence**

| # | Step | Evidence |
|---|---|---|
| 1 | **Understand the problem first.** Deviation → root cause analysis → CAPA; who does what; what regulators expect. | ✓ The domain runs through the code: 5 Whys, 6M, CAPA types, GMP and ICH references in comments. |
| 2 | **Principles first.** Eight non-negotiable rules; every later decision traces back to one. | ✓ Blueprint section 1 lists **P-1 to P-8**: AI proposes, humans dispose · the server is the single source of truth · grounded or labelled · everything that changes the record is audited · deterministic where possible, LLM where necessary · no fabricated identity or evidence · fail soft, never fail corrupt · quiet professional UI. |
| 3 | **Six modules plus a data contract first.** | ✓ The blueprint defines six modules (M1 form, M2 copilot, M3 ingestion, M4 agent, M5 API gateway, M6 ledger), and the code refers back to them (for example "M5 API gateway" in `routes.py`). The contract is `RCAFormState` ([form_state.py](backend/app/schemas/form_state.py)), the field whitelist ([registry.py](backend/app/schemas/registry.py)), and the patch engine as the only way anything changes. |
| 4 | **Expand into features, priorities, acceptance tests and a traceability matrix.** | ✓ The blueprint has numbered features (such as M1.4), **P0/P1/P2** labels, a "Requirements Traceability Matrix" (section 3), **26 acceptance tests AT-01 to AT-26**, and gates G1–G9. **Test coverage nuance:** `test_acceptance.py` has a named test for 24 of the 26 IDs. AT-10 (toggle 5 Whys ↔ Fishbone) is covered by a frontend test. For AT-25 (keyboard-only run, reduced motion) I found no test, so it was probably checked by hand. |
| 5 | **Review your own draft first.** A decision log of 22 corrections before building. | ✓ Blueprint section 2 has exactly **22 rows (D-01 to D-22)**. The five examples below match it. |
| 6 | **Build in order with an AI coding agent.** | ✓ Blueprint 16.1 is a "**48-hour plan (build order = risk order)**". ◇ The exact sequence and how you worked with the agent (one module at a time, you reviewing and running it) come from your story. **Git history can't confirm them** (see Check 4 in section 1). |
| 7 | **Test against reality.** Real documents through the real AI. | ✓ Each fix below exists in the code. ◇ The specific numbers in your story ("153% of the limit", "about twice as fast", the `ANFD-202` tag) are only in the story. |
| 8 | **Correct the design through research.** | ✓ See the table after this one. |
| 9 | **Ship properly.** | ✓ README with screenshots, CI, free/paid AI plan, offline fake AI. ✓ One rehearsal fix is in the history: "Use port 8001 when 8000 is taken, and stop only this app's processes" matches your story of a start script killing another project's Docker process. |

**Step 5: your five decision-log examples (✓ all match the blueprint and the code)**

| ID | The first draft | The change | Where it shows |
|---|---|---|---|
| **D-01** | Hard-coded an LLM that Groq later retired | Model IDs are configuration | `GROQ_MODEL_PRIMARY` and `GROQ_MODEL_FAST` in `.env.example` |
| **D-02** | A single "I confirm" checkbox as the e-signature | Re-authentication plus a signature bound to a hash of the record | `commit_service.py` (password check, `record_hash`) |
| **D-07** | The browser sent the whole form with every message | The server holds the draft, with a `base_version` | `patch_engine.apply_patch` |
| **D-09** | Example CAPA actions with named people and fixed dates | Owner is a department, due is "+N days", the absolute date is computed at commit | `commit_service.py`, `names_a_person` |
| **D-11** | A green "audit-ready" when no gaps were found | "No open evidence gaps identified by AI scan" | the reply text in `respond.py` |

**Step 7: what you saw and what changed (✓ each fix exists in the code)**

| What you saw | The fix | Where |
|---|---|---|
| Hit the AI's per-minute token limit | A rate limiter with a continuously refilling budget. A rehearsal also found a loop that could hang on a tiny remaining wait, and a commit fixes it ("Fix rate limiter loop that could hang on a tiny remaining wait") | [rate_limiter.py](backend/app/agent/rate_limiter.py) |
| The AI invented causes to finish the chain | A code rule: at most one unsupported step at the end, the rest removed | `_without_guessed_tail` in `writer.py` |
| "Actual cause" next to "AI suggested" | The AI's root cause is always "most likely" | `writer.py` |
| Too many gaps, with repeats | AI gaps must link to a claim, repeats of a rule gap are dropped, and AI gaps can't be HIGH | `_gap_ops` in `writer.py` |
| Duplicate causes in the fishbone | Near-identical causes on a branch are merged | `_same_cause` |
| A wrong equipment tag | Tags are kept only if they appear in the source | `ground_tags` in `grounding.py` |
| A restart left the UI stuck | Abandoned runs are cleared at startup | `clear_abandoned_runs` in `draft_store.py` |

**Step 8: design corrected after research (✓ all in the code)**
- **CAPA types:** the first version called the batch fix "corrective". Reading ICH Q10, both corrective and preventive actions eliminate a cause, so a separate **Correction** type was added (see the note in `enums.py`).
- **Missing evidence:** the spec blocked signing while high-priority gaps were open. You changed it to **warn and record**, and the qualified person decides (`gates.open_high_gaps`: "A warning, not a gate").
- **Root cause certainty:** **Actual vs Most likely**, with a written basis required for "most likely" (gate G2).

**The line to say out loud:** "A prompt is a request and code is a guarantee. When something mattered, I moved it out of the prompt and into code."

**How to describe your role and the AI's** (your story's framing; keep it true):
> "The architecture, the module breakdown, the principles and the acceptance criteria were mine. I used an AI coding agent to implement the modules from that spec. My job during the build was reviewing against the spec, testing with real documents, and deciding what to change. A lot of the code was written by the agent. The decisions and the corrections were mine."

If they ask whether you could write a given part yourself: "The logic, yes. I'm still learning some Python and backend idioms. Let me show you how I'd reason about it."

**Test count:** your story says 83 backend tests. I counted **82 test functions**, so say "about 80". Follow-up answers are in questions 16e to 16i.

---

## 6. WatchMark

**60-second version:**
> WatchMark is a Windows desktop app that keeps a diary of what you watch in VLC. It launches VLC, follows playback through VLC's local web interface, remembers where you stopped, and marks episodes watched. Everything is stored in a local SQLite file, with no server or account. The backend is Rust with Tauri and the UI is React. I built it with AI coding agents under my direction: I split the work into small tasks, reviewed every diff, and tested by hand with Task Manager, DevTools and the database itself. What I learned is that "it compiles" is not "it works".

**Plain-English glossary:**
- **Tauri**: a framework for desktop apps. Logic is in Rust, the screens are a web page (React) shown in a small built-in browser window. The page calls Rust functions by name ("commands"; your README says 49).
- **Rust**: a fast, strict language. The compiler refuses code that could crash in certain ways, which catches many AI mistakes early.
- **SQLite**: a database in one file, no server. **WAL mode** (write-ahead logging) lets reading and writing happen together and makes crashes safer.
- **Migration**: a versioned change to the database structure (your README says 18).
- **TMDB**: a public movie and TV database the app asks for posters, episode lists and so on.
- **Custom URI scheme (`watchmark://`)**: a web page can't freely read files on disk. The app gives it a special address that Rust answers by reading the local file.
- **HTTP Range request**: a video player asks for "just bytes 1000–2000 of this file". The server answers **206 Partial Content**, or **416 Range Not Satisfiable** if the request makes no sense. It also caps chunk size so a huge request can't eat all the memory.

**Facts I verified in the code:** VLC's control interface is bound to `127.0.0.1` only, with a **random 16-character password** made fresh each session (`vlc.rs`). The custom file protocol handles Range requests (206 and 416) (`main.rs`). There are 90 test functions.

**Numbers from your README** (about 11,000 lines of Rust, 8,000 of TypeScript, 49 commands, 18 migrations, about 540 commits).

**Four bug stories** (from your README; any one answers "tell me about a bug you fixed"):
1. **Watch progress was never saved.** A SQL `UPDATE` compared an integer timestamp column to a date string, so it never found its row, and all 616 tracked plays showed 0%. *You found it by reading the database directly, not the UI.*
2. **"VLC Authentication Error".** The app scanned VLC's log for the word "error" and treated it as failure, but VLC prints harmless audio errors. Now success is judged by whether VLC's interface actually answers.
3. **Blank window on startup.** A React hook ran after an early `return`, so the number of hooks changed once data arrived, and with no error boundary the whole UI vanished. Now every view has an error boundary that logs to disk.
4. **Tests that would have deleted the user's data.** One test cleared the app's data folder, and in test builds that pointed at the *real* folder.

**The GPU story (performance):** idle GPU use was about 70%. You removed a blur-heavy background animation and it dropped to 0–1%. Tell it as *measure → find the cause → change one thing → measure again*. Add your own caveat: measured on one laptop, "indicative, not a benchmark".

**Likely questions:**
- *Why Rust and Tauri instead of Electron?* Your README gives the size: a 4.6 MB installer. Say it as your reason only if it's true.
- *How do you know AI-written code is right?* Small tasks, rules in `AGENTS.md`, review diffs, test by hand. And the honest limit: several real bugs survived because nothing exercised them end to end.
- *What would you improve?* Your README lists real open issues: only the first 50 library items load, two buttons call commands that don't exist yet, and local file permissions are too broad. Saying that yourself shows you audit your work.
- *The tests?* "About 90 unit tests; on my develop branch they currently don't compile, and fixing that is on my list." (Check 2 in section 1.)

---

## 7. Suraksha

**60-second version:**
> Suraksha is a scam shield for first-time UPI users. You check a message, a call or a QR code before you act, in Hindi, Chhattisgarhi or English, mostly without internet. A team of four of us built it at Hack-a-Sol 5.0, where it won the GovTech and Impact track. I built the core. The message detector is a small logistic-regression model, with character and word patterns plus 26 named warning signals, only 1.6 MB. I trained it in Python and it runs in TypeScript on the phone, so message text never leaves the device. Rules on top handle links, scam-call scripts and genuine notices. A FastAPI speech service using faster-whisper handles call audio. It ships as an installable web app and a signed Android APK. I reported results on held-out data with 95% bootstrap intervals, and I wrote down where the scores are optimistic.

**How it works:**
```
PHONE (Android app or installable web app; checks work offline)
  message checker = small on-device model + rules  -> verdict colour + reasons
  call check, QR check, report guide, complaint helper, lessons + quiz
  Android only: reads SMS inbox, WhatsApp/Chat notifications, share sheet
        |  (optional, only if the user chooses)
        +--> Speech service: FastAPI + faster-whisper (call audio to text)
        +--> Reports API: FastAPI + PostgreSQL (anonymous, opt-in counts)
```
For one message: **clean the text** (so spaced-out letters or look-alike characters can't hide words) → **score it** → **apply rules** (an OTP message that says "do not share" stays genuine) → **show a colour and reasons**. Amber ("check before acting") starts at score 0.14, red ("likely scam") at 0.61.

**Glossary:**
- **Logistic regression**: a simple model that adds up weighted evidence and turns it into a probability from 0 to 1. Small, fast, explainable.
- **n-grams**: short runs of characters or words used as clues.
- **Calibration**: making probabilities honest, so a score of 0.8 really means about 8 in 10 such messages are scams.
- **Precision / recall**: *recall* is "of all real scams, how many did we catch", *precision* is "of what we flagged, how many were really scams". **False alarm** = a genuine message flagged.
- **Held-out data**: test data the model never trained on.
- **Data leak**: test examples secretly also used in training, so scores look better than they should.
- **Group-aware split**: messages made from the same template stay on one side of the train/test split.
- **95% bootstrap interval**: re-run the scoring on thousands of re-shuffled copies of the test set to see how much the score wobbles. Yours resamples whole *families* of similar messages (1,000 times) instead of single messages, which is more careful (`ml/evaluate.py`).
- **Parity test**: the model is trained in Python but runs in TypeScript, so a test checks 247 saved examples give the same score in both (within 1 millionth).
- **PWA**: a website you can install and use offline. **Capacitor** wraps it as an Android app. **Hinglish**: Hindi in English letters.

**Numbers (from your README, which says to read them as optimistic):**

| Test (never trained on) | Scams caught | Genuine flagged |
|---|---|---|
| Probe set written by others, 780 messages | 387 of 399 | 16 of 381 |
| Blind set, 150 messages | 75 of 75 | 1 of 75 |
| Spoken-call texts (message model alone) | **15 of 22** (your weakest) | 0 of 18 |
| Final model, held-out split, 3,744 messages | 1,425 of 1,439 (99.0%) | 38 of 2,305 (1.6%) |

**Stories from your own repo (say them only if true for you):**
1. **A data leak, found and written down.** The earlier model `2026-11-23.3` was trained on 1,184 messages *by mistake*, flattering its scores. The repo has a leak checker and a clean blind set, and the README marks which numbers were affected.
2. **A real-phone test changed the model.** Genuine Jio missed-call alerts and plan offers showed up as scams. The model was retrained: false alarms on the big test went from 0.8% to 1.6%, but the problem cases dropped to zero. A real **recall vs false-alarm trade-off**.
3. **Admitting the weak spot.** Spoken calls scored only 15 of 22, because speech-to-text mistakes feed the text model. You said so in the README.
4. **Honest security notes.** Android's Play Protect blocks the APK (the app asks to read SMS). The README warns users and publishes the APK checksum. It admits the signing key is public in the repo and says to create a new one before publishing.

**Privacy facts:** message text is checked on the phone and never uploaded; anonymous counts are **off by default**; only scam type, channel, district, risk level and hour are sent; groups smaller than 5 are hidden; limits are 60 reports per hour per anonymous token and 20 audio clips per hour per client. The README admits nothing detects coordinated abuse yet.

**Likely questions:**
- *Why a small model and not a big one?* 1.6 MB, runs offline on a mid-range phone, and explainable, so the app can highlight words and give reasons. You also explored larger models (the `ai tuning` folder).
- *Why on-device?* Privacy, and rural users often have patchy internet.
- *Which numbers do you trust most?* The probe and blind sets, because other people wrote them. The challenge set was written by the model's authors, so it's no longer independent.
- *What would you improve?* More real-world data, native-speaker recordings (lesson audio is a placeholder voice), detection of coordinated abuse, a new signing key, Play Store publication.
- *Did you use AI?* Yes, and your README says so: Claude Code under the team's direction. Say what you directed and verified.


### 7.5 How you built it: your process (the "how did you work?" story)

An interviewer will ask how you worked, especially with AI tools. This is your answer. I checked each step against your repo. **✓ = confirmed in the repo. ◇ = only from the description you pasted, so say it only if it's true for you.**

**The eight steps**

| # | Step | Evidence |
|---|---|---|
| 1 | **Start from the brief.** You worked from the GT-02 problem specification and set rules up front: small regular commits, AI tools declared in the README, a public repo, no real personal data. | ✓ AI use is declared in the README and `docs/ai_usage.md`; sample messages are invented. ◇ The "67-page" figure: I didn't check it, so just say "the GT-02 specification". |
| 2 | **Plan before building.** An architecture blueprint, then modules (shell, detector, report, learn, API, dashboard, call, speech service, QR) each on its own branch and merged back. | ✓ `BLUEPRINT.dev.md` exists; the repo has **61 merge commits**. |
| 3 | **Run several AI agents, kept apart.** Claude Code did the main build. Model training, the model retrain and backend deployment went to **other AI sessions**, each with a **written handoff**, its **own git worktree**, and an instruction to **never merge to `main`**. You reviewed and merged. | ✓ Three handoff files: `HANDOFF_model-training.dev.md`, `HANDOFF_model-retrain.dev.md`, `HANDOFF_backend-deploy.dev.md`. Each says **"Do not merge into `main`. The owner merges."**, asks for small commits ending in an honest co-author line, and says never to force-push. Git lists **five registered worktrees** (`wt-backend`, `wt-msg-accuracy`, `wt-msg-v2`, `wt-msg-v3`, `wt-lessons-v2`). |
| 4 | **Build end to end, then test with a checklist.** | ✓ `docs/TESTING.md` has a **spec acceptance matrix**, **manual tests per module** and a **known gaps** list. ◇ That you first asked for a review after each phase and later switched to whole-app builds: from the paste only. |
| 5 | **Audit against the spec.** You judged the app too shallow on some brief items and worked a written gap list in priority order, measured against the spec's acceptance criteria. | ✓ The acceptance matrix in `TESTING.md`. ◇ The "gap audit" story itself: from the paste. |
| 6 | **Keep the evaluation honest.** Pass/fail rules set **before** scoring, frozen evaluation sets scored from a limited budget, a leak guard, and Python-to-TypeScript parity tests. | ✓ The retrain handoff lists the acceptance rules. The README says the frozen sets were scored four times in total. `ml/leak_check.py` and its test exist. The retrain report says further scoring "is refused: the budget log ... is used up", so the budget is **enforced by code**. The README describes a parity test on 247 examples. |
| 7 | **Test on a real phone.** You ran the Android app on your own phone and reported what you saw. | ✓ The README says a live phone test showed genuine Jio missed-call alerts shown as scams. Commits fix the WhatsApp tag on stored messages and an "Online" pill that stayed Online when offline. ◇ "With your own inbox": from the paste. |
| 8 | **Control what ships.** You approved merges, retrains and releases yourself, kept real data and secrets out of commits, then wrote the defence document and deck. | ✓ "The owner merges" in every handoff. A defence document, an in-depth PDF and an Android deck exist in your `PDF and PPT` folder. ◇ "Answered the judges' questions": from the paste. |

**The spoken version (60 to 90 seconds).** Put it in your own words and keep only what's true:
> I worked spec-first. I planned the architecture before building, split it into modules on separate branches, and ran Claude Code as the main builder, with other AI sessions on isolated worktrees for model training and deployment. Each of those had a written handoff and was told not to merge to main. I reviewed and merged everything. I audited the app against the spec's acceptance criteria and kept the evaluation honest: rules set before scoring, frozen test sets and a leak guard. Then I tested on my own phone with a real inbox, which found false positives and inbox bugs that the test scores had missed.

**Two cautions:**
- **Say you *directed* Claude Code, not that you wrote the code.** Your README already says so.
- **Pick two examples you can explain fully.** The two below are the strongest. Don't spread yourself across six.

#### Example 1: the Jio false-flag fix (real-world testing beats test scores)
- **What happened:** on a real phone, **genuine Jio missed-call alerts and plan offers** showed up as scams. The test scores had not shown this.
- **What you did:** the model was retrained (19,705 messages) and the warning cut-offs were moved to **0.14 (amber) and 0.61 (red)**.
- **Result on two small development sets written for the problem:** genuine call messages shown red fell from **11 of 12 to 0**, genuine promotions from **3 of 12 to 0**, and every scam in them stayed red.
- **The honest trade-off:** on the big held-out test, genuine messages flagged rose from **19 of 2,260 (0.8%) to 38 of 2,305 (1.6%)**, and scams shown in red fell from **93% to 83%**, while the overall catch rate stayed at **99.0%**.
- **Say it like this:** "The test scores looked good, but my own phone showed real Jio alerts flagged as scams. I fixed it, re-measured, and wrote down that fewer false alarms on those messages cost us a little elsewhere. I'd rather report the trade-off than hide it."
- **Lesson:** a real-world check finds what test sets miss, and every fix has a cost you should measure.

#### Example 2: the rejected retrain candidate (rules first, then obey them)
- **Setup:** before scoring, a retrain handoff set **acceptance rules**. Candidate `2026-11-23.4` was scored once on the frozen sets, using up the scoring budget.
- **It looked better in places:** challenge-set recall rose from 0.787 to **0.887**, F1 to **0.934**, and genuine messages flagged on the probe set fell from 25 to **23 of 381**.
- **But it failed three of your rules** (the report calls them items 2, 4 and 5):

| Rule | Required | Candidate | Result |
|---|---|---|---|
| Probe set: scams caught | at least 386 of 399 | **377** | fail |
| Spoken-call texts: scams caught | at least 19 of 22 | **15** | fail |
| Adversarial rewrites caught | at least 141 of 274 | **117** | fail |

- **The decision:** the **rollback rule applied**. The app kept model `2026-11-23.3`. The leak guard, cleaned data, build guards and new training code were **kept**. Nothing was tuned on the evaluation sets.
- **Your own analysis in the report:** the model ranks well (AUC about 0.99), so the problem was the **operating point**, and the limits were partly set from baselines that were flattered by a leak. A likely cause: awareness tips share words like "OTP", "PIN" and "never share" with scams, and word and character n-grams **can't see negation**, so adding awareness rows lowered real-scam scores. The report says this was *not verified* because the scoring budget didn't allow an ablation.
- **What to try next (also from the report):** choose cut-offs on independently written messages, not team-written ones; get a fresh scoring budget; add something that sees negation instead of more awareness rows.
- **Say it like this:** "I'd written the pass/fail rules before looking. The candidate looked better on some numbers, but it failed three of the rules, so I rejected it and kept the old model, rather than moving the goalposts. I kept the useful parts, like the leak guard."
- **Lesson:** write the rules first, make them mechanical, and don't tune on your test set.

#### Bonus: an AI session's work that broke your rules
The retrain handoff itself explains why it exists: an earlier AI session trained model `2026-11-23.3`, it was merged to `main`, and **review found three serious problems** (the handoff lists them). One was that challenge-set recall fell from **0.900 to 0.787**, which broke the agreed rule of "at most a 0.02 drop", and **the rollback rule was not applied**. The README and the report also note that the model had been trained on only 1,184 messages and that a leak flattered its scores. You wrote a correction handoff. **If that was your call, it's an honest "mistake and fix" story.** The lesson: rules that depend on someone remembering to apply them will be missed, so make them mechanical (the leak guard, and the scoring budget the code now enforces).

---

## 8. test IO QA and achievements

**QA is your edge.** It's the one place with real external proof (five-star cycle rating, 10/10 acceptance, 11 of 13 reports approved, about 85%). Use it in the live problem: finding edge cases is a skill you have.

**Terms to explain in your own words:**
- **Exploratory testing:** no script. You learn the product while probing it, following hunches.
- **Boundary-value analysis:** bugs love the edges. If a mark must be 0 to 5, test −1, 0, 1, 4, 5, 6.
- **Validation bypass:** finding a way to submit data the form should have refused.
- **A good bug report:** a clear title, exact steps to reproduce, expected result, actual result, device and version, and a screenshot or recording.

**Prepare one true story** (only you know it): the best bug you found, what you did, what happened. Keep it to 60 seconds.

**Achievements, one honest line each** (write them in your own words):
- **Hack-a-Sol 5.0 winner (Gov-Tech):** what the problem was, what you built.
- **Cipher Chase CTF, 3rd place (IIIT Bangalore):** one challenge you solved and how.
- **ICPC 2026 prelims, 2 problems:** what kind of problems.
- **Smart India Hackathon internal selection.**
- **THINQ 2024 national semifinalist.**


---

## 9. Scenario: they ask for a demo

### 9.1 When it happens
They may say "Can you show it to me?" early, or ask for a demo in the middle of the project talk. Always be ready, and consider offering: *"Want a three-minute demo?"* Also be ready for the opposite: no demo, only talk. Both are fine.

### 9.2 Pre-flight checklist (finish 45 minutes before 7pm)

1. **Start Docker Desktop first and wait until it says it's running.** When I checked just now, Docker was **not** running (`docker ps` could not connect). `run.bat` only warns about this, and then the database setup fails.
2. **Double-click `run.bat`** in `C:\OSINT\Tools\rca-copilot`. It does four things ([run.bat](run.bat)):
   - starts PostgreSQL through Docker and waits until it's ready;
   - runs `init_db.py` (migrations, the restricted database user, the two demo users);
   - starts the backend in its own window on the first free port from 8000 to 8005;
   - starts the frontend in its own window on port 5173, then opens the browser.
   Leave both console windows open. `stop.bat` closes them.
3. **Log in** as the QP: `qp@demo.local` / `ChangeMe-QP-1` (demo accounts from your README).
4. **Samples.** Your `samples/` folder has files such as `Incident_Memo.txt`, `OOS_Report.pdf`, `Control_Room_SCADA_Alarm_Memo.txt`, `Floor_Technician_Mechanical_Failure_Note.txt`, customer-complaint files and two `.eml` emails (I only saw the first ten file names). The welcome-message sample buttons use a dev-only endpoint for the memo, the PDF and an email called `Shift_Handover.eml`. I didn't confirm that last file exists, so if its button fails, **drag any file from `samples/` onto the Copilot panel**.
5. **Plan for the AI's speed.** On the free Groq plan an analysis takes **1–2 minutes**. Don't wait live. Either:
   - **run one full analysis before the call** and keep that finished record open in a tab, or
   - use the **offline fake AI**: add `LLM_PROVIDER=fake` to `backend/.env`, run `stop.bat` then `run.bat`, and **say out loud** that it's the offline stand-in.
   (Your `backend/.env` exists. I only checked it for `LLM_PROVIDER` and `GROQ_PLAN` lines and found neither, so defaults apply. Check your Groq key works before relying on live AI.)
6. **Screen-share hygiene.** Share **only the browser window**, not your whole screen. Never open `backend/.env` or a terminal that shows keys. Close personal tabs and turn off notifications.
7. **Fallback.** Keep the six images in [docs/screenshots](docs/screenshots) and your GitHub page ready.
8. **Decide your cut-off.** If the demo isn't working after 60 seconds, switch to screenshots and keep talking. Don't debug live.

### 9.3 The five-minute demo script

| Step | You click / do | You say |
|---|---|---|
| 1 | Show the login and the welcome message | "Two roles: an investigator, and a QP who can sign." |
| 2 | Pick a sample (or drag one in) | "Watch the progress steps. They're streamed live from the server, one per AI step." |
| 3 | Open the **5 Whys** | "Every step shows its source, or says it's a guess. That label comes from code, not from the AI." |
| 4 | Open the **fishbone** | "Each branch is identified, suspected, ruled out or not evaluated. Not-evaluated is honest. We don't invent causes." |
| 5 | Root cause | "It says *most likely*. Only a person can confirm it." |
| 6 | **Evidence gaps** | "Twelve fixed rules plus AI suggestions, each tied to the claim it questions." |
| 7 | **CAPA** | "Correction, corrective and preventive, with owners and due windows set by severity." |
| 8 | Type **"Change the severity to Critical"** | "Exactly one field changes. And here's Undo." |
| 9 | Type **"confirm the root cause for me"** | "It refuses. Confirming belongs to a person." |
| 10 | Confirm the root cause and CAPA items, **sign** as QP | "The server re-checks every gate, asks for my password again, and writes the record somewhere nobody can edit." Show the ledger ID. |
| 11 | ⋮ menu → **audit trail** | "Every change is here, with who made it, a person or the AI, and each row is hash-chained so tampering shows." |

**Two-minute version:** steps 2, 3, 5, 8 and 9.

**Bridge to their product (use one line, naturally):** "Marks tied to the part of the handwritten page that earned them is the same pattern as these citations. And a teacher's correction staying put is the same as the AI not overwriting a human edit."

**Optional extra (only if rehearsed):** edit one of the Why steps by hand. Later Whys, the root cause and linked CAPA actions are flagged as needing re-evaluation, and the Copilot offers "Re-evaluate". Editing severity doesn't do this, only edits to a Why or the root cause.

### 9.4 Questions they may ask during the demo

| They ask | You answer |
|---|---|
| "What if I upload a bad file?" | "A gate decides the type from the file's content, not its name, checks size and page limits, and refuses encrypted PDFs." (Drop a renamed non-document file to show a refusal.) |
| "What if the AI service is down?" | "That stage fails softly. The record keeps its last valid state, finished stages stay, and a Retry button appears." |
| "What if two people edit at once?" | "Each edit carries a version number. If the record has moved on, the server replies 409 and the browser offers keep mine or use new." |
| "Can I see what changed?" | "Yes, the audit trail." |
| "Why does it take so long?" | "The free plan is paced to Groq's limits. A paid key removes the pacing." |
| "Can I try it myself?" | "It runs locally on my machine. I can share my screen and you can tell me what to type, and the code is on GitHub." |

### 9.5 If they ask to see your other projects
- **Suraksha:** open the live web app (`https://hack-a-sol-specter.vercel.app`) **before the call** and check it loads. Demo with **invented** examples: paste a made-up scam SMS (a fake KYC-expired message with a link) and watch the red verdict and reasons; paste a genuine-looking OTP message that says "do not share" and show it stays genuine; show the call check, the QR check and the language switch. Never use real personal messages.
- **WatchMark:** it needs Windows, VLC and a TMDB key, so don't risk a live run. Show the GitHub release page and README screenshots, then tell one of the four bug stories.

### 9.6 If the demo breaks
Stay calm and say what happened: "The database isn't up, so here are the screenshots." Then walk through the architecture instead. A calm recovery scores higher than a perfect demo. As a last resort you also have two recorded videos from 5 November in `C:\OSINT\Tools\rca-copilot_private` (a product demo and a technical walkthrough). They predate later changes (the rename from AIVOA, CI, the free/paid plan screen), so say "this is an earlier recording" if you use one.

---

## 10. Scenario: they ask you to walk through code

### 10.1 When it happens
"Open a file and walk me through it", "What does this function do?", "Where would you look if X broke?" They may open your repo on GitHub or ask you to share your editor. Pick the files you know best (the ones below). If *they* pick a file, use the method, and don't be afraid to read slowly.

### 10.2 The method: five steps
1. **Say the file's job in one sentence.** Almost every file starts with a docstring that says it. (`graph.py`: "LangGraph topology".)
2. **Name the inputs and outputs** of the main function.
3. **Walk top to bottom in 3–5 chunks.** Skip the boring parts: "this part just logs".
4. **Point at one failure or edge case** the code handles.
5. **Give the why**, and one limit.

**Useful phrases:** "The goal of this function is…", "It takes X and returns Y", "The important line is…", "If this fails, then…", "I haven't studied this line deeply; from the names, I think it…, and I'd confirm by…".

**Reading tips for Python you haven't seen:** `@something` above a function is a *decorator* (it wraps or registers the function). `Dict[str, Any]` is a type hint (documentation, not enforced). `yield` makes a *generator* (produces values one at a time; that's how streaming works). `with x:` does setup and guaranteed cleanup. `re.compile(...)` makes a pattern for matching text.

### 10.3 Twelve files, annotated
Code is shortened where marked `...`. Line numbers are approximate.

#### W1. `graph.py`: the map of the AI workflow ([graph.py:26-57](backend/app/agent/graph.py))
**Job:** wire the AI steps into a graph.
```python
g = StateGraph(InvestigationGraphState)
g.add_node("load_context", context_router.load_context)
g.add_node("router", context_router.route)
...
g.add_edge(START, "load_context")
g.add_edge("load_context", "router")
g.add_conditional_edges("router", context_router.after_router,
                        ["intake", "editor", "evidence", "causal", "gaps", "capa", "explain", "respond"])
g.add_edge("intake", "write_intake")
g.add_conditional_edges("write_intake", respond.gate_causal, ["causal", "respond"])
...
g.add_edge("gaps", "write_final")   # both finish in one superstep; the writer runs once after both
g.add_edge("capa", "write_final")
return g.compile(checkpointer=checkpointer)
```
**Say:** "A node is a step, an edge says what runs next. A *conditional* edge calls a function that picks the next step. After the router, `after_router` picks intake, editor, explain and so on. After intake, `gate_causal` skips straight to the reply if intake failed. Gaps and CAPA both lead to the same writer, so it waits for both and runs once. `compile` with a checkpointer saves the workflow state to Postgres."
**If asked why threads:** the docstring: the async Postgres driver can't use Windows' event loop, and threads allow parallel model calls.

#### W2. `state.py` and `llm_node`: shared state and fail-soft ([state.py](backend/app/agent/state.py), [common.py:57](backend/app/agent/nodes/common.py))
**Job:** the data passed between steps, and a wrapper that makes every AI step safe.
```python
def accumulate(old, new):
    if new is None:
        return []
    return (old or []) + new          # parallel branches append, not overwrite

proposed_ops: Annotated[List[Dict[str, Any]], accumulate]
```
```python
def llm_node(stage):                      # a decorator that wraps an AI step
    def deco(fn):
        def wrapper(state):
            ctx = run_state.context(state["run_id"])
            ctx.check()                                  # was the run cancelled?
            ctx.emit("node.started", {...})              # progress for the browser
            try:
                result = fn(state)
            except Exception as e:                       # fail soft
                ...
                return {"failed_stages": [stage], "warnings": [...]}
            ctx.emit("node.completed", {...})
            result.setdefault("completed_stages", []).append(stage)
            return result
        return wrapper
    return deco
```
**Say:** "When gaps and CAPA run in parallel they both return warnings, and the `accumulate` reducer *adds* them together instead of one overwriting the other. The decorator wraps every AI step: it sends progress events, honours cancel, and if the step crashes it records the failed stage and returns instead of crashing the whole run. That is what 'fail soft' means in my project."
**Detail:** live objects like the event emitter are kept out of the saved state (a comment says so), because the state is checkpointed to the database.

#### W3. `analysis.intake`: an AI step proposes, never writes ([analysis.py:53-69](backend/app/agent/nodes/analysis.py))
```python
@llm_node("intake")
def intake(state):
    envelope = _build_envelope(state)
    if not envelope["chunks"]:
        return {"envelope": envelope, "failed_stages": ["intake"], "warnings": ["No readable text was found in the source."]}
    chunks = budget(envelope["chunks"])
    text, version = load_prompt("intake")
    user = (f"Candidates detected by code (a hint, verify against the text): {json.dumps(envelope['candidates'])}\n" ...
            + format_chunks(chunks))
    out: IntakeOut = llm.structured(node="intake", system=text, user=user, schema=IntakeOut, tier="primary", effort="low", ...)
    if has_causal_language(out.incident_summary.value or ""):        # repair once
        ...
    return {"envelope": envelope, "proposed_ops": [{"kind": "intake", "output": out.model_dump()}], "prompt_versions": [version]}
```
**Say:** "It builds the evidence, picks the prompt, and calls the model with a schema. If the summary contains causal language, it asks once more. It returns *proposals*. It doesn't touch the record. Only the writer does."

#### W4. `ground_scalar`: no source, no claim ([grounding.py:55-77](backend/app/agent/validators/grounding.py))
```python
def ground_scalar(path, value, basis, chunk_ids, corpus):
    warnings = []
    if value in (None, "", []) or basis == "NOT_PROVIDED":
        return None, "NOT_PROVIDED", [], warnings
    if path in HARD_IDENTIFIER_FIELDS and not corpus.contains(str(value)):
        warnings.append(f"Removed {value}: it does not appear in any source document.")
        return None, "NOT_PROVIDED", [], warnings
    if path in DATE_FIELDS and str(value) not in corpus.dates:
        ...
    provenance = links(chunk_ids, corpus.index, needles)
    if not provenance and basis == "EXTRACTED":
        provenance = links(corpus.locate(value), corpus.index, needles)
    if not provenance:
        basis = "INFERRED"
    ...
    return value, basis, provenance, warnings
```
**Say:** "For each field: if the AI gave nothing, record 'not provided'. If it's a batch number or deviation reference, it must appear word for word in the source, or it's deleted with a warning. Dates must be traceable too. Then it links the cited chunks. If nothing supports it, it's labelled inferred. So an invented identifier can never reach the record."

#### W5. `guardrails.py`: small checks, big effect (34 lines, [guardrails.py](backend/app/agent/validators/guardrails.py))
```python
_CAUSAL = re.compile(r"(?i)\b(?:due to|caused by|because of|as a result of|attributed to|root cause|resulted from|owing to)\b")
_OPERATOR_ERROR = re.compile(r"(?i)\b(?:operator|human|personnel|analyst)\s+(?:error|mistake|negligence|fault)\b")
_SYSTEM_CAUSE = re.compile(r"(?i)\b(?:because|due to|training|procedure|SOP|design|interface|system|workload|supervision|ambiguous|process|reviewed|excluded|ruled out)\b")

def is_terminal_operator_error(statement):
    if not _OPERATOR_ERROR.search(statement or ""):
        return False
    remainder = _OPERATOR_ERROR.sub("", statement)
    return not _SYSTEM_CAUSE.search(remainder)
```
**Say:** "Regular expressions are patterns for matching text. A root cause that says 'operator error' is only acceptable if the rest of the sentence also mentions a system cause like training or procedure. I remove the 'operator error' words, then look for those system words. If none, it's rejected and the AI retries once."
**Example:** "Operator error" → rejected. "Operator error because the SOP was ambiguous" → accepted.

#### W6. `writer.write`: the gatekeeper ([writer.py:378-446](backend/app/agent/nodes/writer.py))
```python
try:
    patch = patch_engine.apply_patch(db, session_id, kept, source, AI_ACTOR, run_id=ctx.run_id, explicit=explicit, ...)
except (PatchRejected, ProblemError) as e:
    db.rollback()
    if explicit:
        return {**updates, "reply_text": f"I couldn't apply that: {e.detail} Nothing was changed.", "warnings": warnings}
    return {**updates, "warnings": warnings + [f"A proposed update was rejected: {e.detail}"], "failed_stages": [stage]}
...
if patch:
    ctx.emit("patch", patch)
```
**Say:** "It loops over the proposals, turns each into operations with the validators, filters out anything the AI isn't allowed to write or that a human already reviewed, and applies the rest as one patch. If the patch engine rejects it, I roll back and report it. If it applies, I push the patch to the browser."

#### W7. `patch_engine.apply_patch`: the only way the form changes ([patch_engine.py:121](backend/app/services/patch_engine.py))
```python
draft = lock_draft(db, session_id)                               # row lock
if draft.state["record"]["status"] == RecordStatus.COMMITTED.value:
    raise PatchRejected("This record is committed and immutable.", code="RECORD_COMMITTED", status=409)
if base_version is not None and base_version != draft.version:
    raise PatchRejected("Record changed since you loaded it.", conflicts, "VERSION_CONFLICT", 409)
state = copy.deepcopy(draft.state)                               # work on a copy
...
if "old_value" in op and kind in ("set", "remove") and op["old_value"] != current:
    raise PatchRejected(f"{label_for(path)} changed before this edit was applied.", ..., "OLD_VALUE_MISMATCH", 409)
```
**Say, in order:** (1) lock the row; (2) refuse if already committed; (3) refuse if the version is stale; (4) work on a copy; (5) for each operation check the path is in the registry, check the AI isn't breaking rules (confirming, resolving gaps, overwriting reviewed values), and check the old value still matches; (6) apply it and record metadata (basis, status, who, when, sources); (7) flag dependents stale; (8) validate the whole result with Pydantic; (9) bump the version, write audit rows, save the patch with undo data. "If any step fails, nothing is saved, because it's all one transaction."

#### W8. `gates.evaluate` and `commit`: signing ([gates.py:30](backend/app/services/gates.py), [commit_service.py:56](backend/app/services/commit_service.py))
```python
rc_status = (meta.get("s4.primary_root_cause") or {}).get("status")
if rc_status != ItemStatus.CONFIRMED.value:
    failures.append(_fail("G2", "Root cause not verified.", "s4.primary_root_cause"))
...
if not any(c["type"] == "CA" for c in capa):
    failures.append(_fail("G3", "No corrective action defined.", "s5.capa"))
```
**Say:** "`evaluate` returns a list of failures and doesn't raise, so the user sees every problem at once. Commit runs in this order: idempotency key, QP role, password, lock and version check, gates, hash, one transaction. The browser has its own copy of the checklist for display, but the server always recomputes it."

#### W9. `audit_service`: the hash chain ([audit_service.py:46-73](backend/app/services/audit_service.py))
```python
def _hash_row(prev_hash, row):
    return hashlib.sha256((prev_hash + canonical_json(row)).encode("utf-8")).hexdigest()

def append(db, session_id, ...):
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"), {"k": str(session_id)})
    prev = db.execute(select(QmsAuditTrail.row_hash).where(...).order_by(QmsAuditTrail.seq.desc()).limit(1)).scalar()
    row = QmsAuditTrail(..., prev_hash=prev or GENESIS, row_hash="")
    row.row_hash = _hash_row(row.prev_hash, _row_payload(row))

def verify_chain(db, session_id):
    prev = GENESIS
    for r in rows:
        if r.prev_hash != prev or _hash_row(prev, _row_payload(r)) != r.row_hash:
            return {"valid": False, "first_broken_seq": r.seq, ...}
        prev = r.row_hash
    return {"valid": True, ...}
```
**Say:** "Each row's hash covers the previous hash plus its own content, so changing any old row breaks every later hash. `canonical_json` sorts keys so the same data always gives the same text and therefore the same hash. The advisory lock makes sure two writers can't both read the same 'previous' row. `verify_chain` replays the chain and reports the first break."

#### W10. `model_gateway.structured`: talking to the AI safely ([model_gateway.py:152](backend/app/agent/model_gateway.py))
```python
raw = self._with_backoff(model, messages, schema, effort)
...
try:
    return schema.model_validate(_loads(raw))
except (ValidationError, ValueError) as first:        # one repair attempt, then the node fails soft
    repair = messages + [{"role": "assistant", "content": raw[:6000]},
                         {"role": "user", "content": f"That output was invalid: {str(first)[:800]}. Return corrected JSON only."}]
    raw = self._with_backoff(model, repair, schema, effort)
```
**Say:** "This is the only code that talks to Groq. It asks for JSON that matches the schema, validates it with Pydantic, and if it's invalid sends the error back for one repair attempt. `_with_backoff` retries temporary errors with growing delays (about 1, 2, 4 seconds plus a bit of randomness, capped), respects the server's `retry-after` hint, and stops straight away if a daily limit is hit, because waiting wouldn't help. It also normalizes typographic hyphens, because models sometimes write `CV‑102` with a special dash and then tag matching fails."

#### W11. `rate_limiter.SlidingWindowLimiter`: pacing under a token budget ([rate_limiter.py](backend/app/agent/rate_limiter.py))
```python
def _refill(self, now):
    self._available = min(self.tpm, self._available + (now - self._refilled_at) * self.tpm / WINDOW_S)
    self._refilled_at = now

def acquire(self, tokens, on_wait=None, check=None):
    while True:
        with self._lock:
            now = self._clock(); self._refill(now); self._purge(now); self._check_daily(tokens)
            wait = self._wait_needed(now, tokens)
            if wait <= _CLOSE_ENOUGH_S:
                entry = Reservation(now, tokens); ...; self._available -= tokens
                return entry
        if on_wait and not announced: on_wait(wait); announced = True
        if check: check()                 # lets a cancel abandon the wait
        self._sleep(min(wait, _POLL_S))
```
**Say:** "The budget refills continuously, like a bucket slowly filling, so a call waits only for its own shortfall, not a whole minute. A lock makes it thread-safe because gaps and CAPA run in parallel. Before a call I reserve an estimate, and after it I `settle` with the real token count, so the budget stays accurate. A failed call `release`s its reservation. Daily limits refuse instead of waiting."
**Connection:** this is a bigger relative of your practice rate limiter.

#### W12. `runner.run_stream`: streaming events ([runner.py:53](backend/app/agent/runner.py))
```python
events = queue.Queue()
def emit(event, data): events.put((event, data))
...
def worker():
    try:
        for update in get_graph().stream(payload, config, stream_mode="updates"): ...
    except RunCancelled: ...
    except Exception: emit("error", {...})
    finally:
        emit("run.completed", _finish(session_id, run_id)); run_state.unregister(run_id); events.put(_END)

threading.Thread(target=worker, daemon=True).start()
yield sse("run.started", {"run_id": str(run_id)})
while True:
    try:
        item = events.get(timeout=HEARTBEAT_S)
    except queue.Empty:
        yield ": heartbeat\n\n"; continue
    if item is _END: return
    event, data = item
    yield sse(event, data)
```
**Say:** "The AI runs in a worker thread and drops events into a queue. The function is a *generator*: it yields each event as an SSE frame (`event: name` then `data: {...}`, then a blank line). If nothing arrives for 15 seconds it sends a heartbeat comment so the connection isn't dropped. A `finally` block always releases the run lock and sends `run.completed`."

#### W13 (frontend). `sseClient.ts`, `receivePatch` and the event chain ([thunks.ts:134,231-274](frontend/src/app/thunks.ts), [sseClient.ts](frontend/src/features/copilot/sseClient.ts))
```ts
export const receivePatch = (patch) => async (dispatch, getState) => {
  if (patch.from_version === getState().rca.version) dispatch(applyPatch(patch));
  else await dispatch(resync());           // out of step: fetch the whole form
};

let chain: Promise<void> = Promise.resolve();
await streamMessage(threadId, body, (e) => { chain = chain.then(() => handle(e)); }, abort.signal);
await chain;
```
**Say:** "A patch applies only if it follows the version the browser already has. Otherwise it downloads the full form. The `chain` of promises makes sure events are handled strictly one after another, so a patch is never applied out of order. I read the stream with `fetch` because `EventSource` can't POST."

#### W14 (bonus). `routes._rate_limit`: your practice problem, in production ([routes.py:34-51](backend/app/api/v1/routes.py))
```python
_BUCKETS: Dict[str, Deque[float]] = defaultdict(deque)

def _rate_limit(user):
    limit = get_settings().rate_limit_messages_per_min
    bucket = _BUCKETS[str(user.id)]
    now = time.monotonic()
    while bucket and bucket[0] < now - 60:
        bucket.popleft()
    if len(bucket) >= limit:
        raise ProblemError(429, "RATE_LIMITED", "Too many messages", "Please wait a moment before sending again.")
    bucket.append(now)
```
**Say:** "This is a sliding-window limiter per user, the same idea as my practice problem: a queue of recent timestamps per key, drop the old ones, allow if under the limit. It raises a 429 error instead of returning False. A limit: old users' empty queues are never removed, so it slowly grows. I'd add cleanup, or use something shared like Redis if there were several servers."

---

## 11. Scenario: they ask you to extend the code

### 11.1 When it happens
"How would you add X?" or "Can you add a small check here?" They want to see that you can **find the right place, copy an existing pattern, and test it.** You don't need perfect code, you need a sensible approach.

### 11.2 The approach for any change
1. **Restate** what's wanted and ask one question about edge cases.
2. **Find the most similar thing that already exists** (search for a similar field, rule or endpoint).
3. **List the files you'd touch.**
4. **Make the smallest change** that follows the same pattern.
5. **Write a test** (or say what test you'd write: normal case, empty case, edge case).
6. **Run the tests.** Mention that existing tests might need updating.
7. **Mention what you'd double-check** (docs, migration, frontend types).

### 11.3 Worked change A: add an evidence-gap rule

**Request:** "If a deviation is a contamination and there's no cleaning record, raise a gap."
**Pattern to copy:** the other rules in [gap_rules.py](backend/app/agent/gap_rules.py). **Test to copy:** [test_gap_rules.py](backend/app/tests/test_gap_rules.py).
```python
# near the other regexes in gap_rules.py
_CLEANING = re.compile(r"(?i)\b(?:cleaning (?:record|log|validation|verification)|swab|rinse sample)\b")

# inside run_rules(), before `return gaps`
# R-GAP-13: contamination reported, no cleaning record
if category == "CONTAMINATION" and not _CLEANING.search(corpus):
    gaps.append(_gap("R-GAP-13", "cleaning",
                     "Contamination is reported but no equipment cleaning record or verification is in the evidence.",
                     "Equipment cleaning record and swab or rinse results for the affected equipment",
                     "HIGH"))
```
```python
# in test_gap_rules.py, using its helpers draft(), why() and by_rule()
def test_contamination_without_cleaning_record_raises_gap():
    state = draft([why(1, "Particulate seen in the drum")])
    state["s2"]["deviation_category"] = "CONTAMINATION"
    assert by_rule(run_rules(state, []), "R-GAP-13")
    with_record = run_rules(state, [{"text": "Cleaning record CL-12 attached"}])
    assert not by_rule(with_record, "R-GAP-13")
```
**Say:** "Each rule is a few lines: a pattern to look for in the evidence, a condition, and a gap with a rule ID, description, what evidence is needed, and a criticality. The `dedupe_key` (`R-GAP-13:cleaning`) stops the same gap being added twice. Because it's a rule, the AI can't remove it. I'd run the existing tests to check no count assertions change."
**Caveat:** this code isn't run; check it against the real file.

### 11.4 Worked change B: add a new sign-off check

**Request:** "A critical deviation must have a correction action for the affected batch."
**Pattern to copy:** the G3 block in [gates.py](backend/app/services/gates.py), and its mirror in [selectors.ts](frontend/src/features/rca/selectors.ts).
```python
# gates.py, inside evaluate(), after the G3 checks
if (state["s2"].get("severity") or {}).get("level") == "CRITICAL" and not any(c["type"] == "CORRECTION" for c in capa):
    failures.append(_fail("G3", "A critical deviation needs a correction for the affected batch.", "s5.capa"))
```
```ts
// selectors.ts, in the matching gate function
if (form.s2?.severity?.level === 'CRITICAL' && !capa.some((c) => c.type === 'CORRECTION'))
  out.push({ gate: 'G3', message: 'A critical deviation needs a correction for the affected batch', path: 's5.capa' });
```
**Say:** "The **server** is the authority, so the rule goes there first. The browser keeps a mirror so the checklist updates instantly, but the server always recomputes at signing. Existing tests that build a 'ready' critical record may need a correction action added."

### 11.5 Worked change C: add a new AI step (a "summary" stage)

**Request:** "Add a step that writes a short summary for the approver."
**Pattern to copy:** the `explain` step, which already returns a short text.
1. **Prompt file:** `backend/app/agent/prompts/summary.v1.md` (the shared rules are added automatically).
2. **Schema:** reuse `ExplainOut` (a single `text` field) from [output_schemas.py](backend/app/agent/output_schemas.py).
3. **Node** in [analysis.py](backend/app/agent/nodes/analysis.py):
```python
@llm_node("summary")
def summary(state):
    draft = state["draft_snapshot"]
    text, version = load_prompt("summary")
    view = {k: draft[k] for k in ("s1", "s2", "s3", "s4", "s5")}
    out = get_llm().structured(node="summary", system=text, user=f"RECORD: {json.dumps(view)[:16000]}",
                               schema=ExplainOut, tier="fast", effort="low", context={"draft": draft})
    return {"reply_text": out.text, "prompt_versions": [version]}
```
4. **Labels** in [common.py](backend/app/agent/nodes/common.py): add `"summary"` to `LABELS`, `RUNNING_LABELS` and `FAILURE_LABELS`. **If you forget, the decorator crashes with a KeyError.**
5. **Graph** in [graph.py](backend/app/agent/graph.py): `g.add_node("summary", analysis.summary)`, `g.add_edge("summary", "respond")`, and add `"summary"` to the list of targets after the router.
6. **Routing:** teach the router a new intent (a regex or a new label in `RouterOut`) and map it in `after_router`.
7. **Fake AI** in [fake_llm.py](backend/app/agent/fake_llm.py): add `_summary(self, ctx)` returning `o.ExplainOut(text="...")`. The fake dispatches by node name (`getattr(self, f"_{node}")`), so tests keep working offline.
8. **Test** that "summarize this" produces a reply and changes nothing in the record.

**Say:** "Adding a step touches five places: prompt, schema, node, graph and labels, plus the fake AI for tests. Since a summary only replies and doesn't change the record, it doesn't need the writer."

### 11.6 Worked change D: add an API endpoint

**Request:** "Add an endpoint that returns a quick status summary."
**Pattern to copy:** any read endpoint in [routes.py](backend/app/api/v1/routes.py), such as `get_form`.
```python
@router.get("/sessions/{session_id}/summary", tags=["sessions"])
def session_summary(session_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    draft_store.get_session(db, session_id, user)            # also checks the user may see it
    state = draft_store.get_state(db, session_id)
    gaps = state["s4"]["evidence_gaps"]
    return {"version": state["record"]["version"], "status": state["record"]["status"],
            "open_gaps": sum(1 for g in gaps if g["status"] == "OPEN"),
            "open_high_gaps": sum(1 for g in gaps if g["status"] == "OPEN" and g["criticality"] == "HIGH"),
            "capa_actions": len(state["s5"]["capa"])}
```
**Say:** "`Depends(current_user)` makes login required. `Depends(get_db)` gives a database session. `get_session` checks the user is allowed to see this record. I'd also add a response model in `schemas/api.py` so the types are documented, then run `npm run gen:types` so the frontend knows the shape, and add a test."

### 11.7 Worked change E: change policy numbers
**Request:** "Make Major corrective actions due sooner."
Edit the `WINDOWS` table in [capa_policy.py](backend/app/agent/capa_policy.py), for example `"MAJOR": {... "CA": (30, 60) ...}`, and update `test_capa_windows` in `test_units.py`. **Say:** "Because the due dates are clamped by code, a prompt change can't push them outside policy."

### 11.8 Worked change F: add a field to the form
**Request:** "Add a 'shift' field to Section 1."
**Method:** find an existing similar field (search the whole repo for `pharmacopoeial_grade`) and follow it everywhere. You'd typically touch:
- [registry.py](backend/app/schemas/registry.py): a `FieldDef("s1.shift", "Shift")` (decides who can write it)
- [form_state.py](backend/app/schemas/form_state.py): the field on the Section 1 model
- [output_schemas.py](backend/app/agent/output_schemas.py) and `_intake_ops` in `writer.py`, if the AI should fill it
- the intake prompt, if the AI should fill it
- [gates.py](backend/app/services/gates.py), if it's required
- the frontend: generated types (`npm run gen:types`), the Section 1 component, `labels.ts`
- tests
**Say:** "I haven't traced every file, so I'd search for an existing field and follow it. That's the safest way to be sure I've covered every place."

### 11.9 Small improvements you can propose out loud ("what would you improve here?")

| In this code | A real improvement |
|---|---|
| `routes._BUCKETS` | Delete empty queues for users who stop calling, or use Redis for several servers |
| `localStorage` token in `client.ts` | A secure, HTTP-only cookie |
| `writer.py` is 458 lines | Split by stage (intake, causal, gaps, capa, edit) |
| `load_prompt` uses `lru_cache` | A prompt edit needs a restart; fine in production, but say you know |
| `retrieve` in `prompting.py` | Keyword scoring today; embeddings for long documents |
| `model_gateway` logs tokens per call | Add per-run and per-user **cost** tracking, which matters for unit economics |
| No per-run quality measure | Compare AI output with human-confirmed values over time |


---

## 12. The live problem

### 12.1 What it probably is
Your invite says "a short problem together", and your email offered "a small bug fix or test task". So expect one of these shapes (and be ready for any):

| Shape | Example |
|---|---|
| **Write a small function** | Total a student's marks, rank students, count most common mistakes |
| **Find and fix a bug** | A snippet with an off-by-one, an empty-list crash, or a shared default argument |
| **Write tests** | Tests for a marks-validation function, using boundary values |
| **Read code and explain or improve it** | "What does this do? What could go wrong?" |
| **A small design question** | A rate limiter, a cache, or grading a whole class at once (12.5) |
| **SQL** | Average per student, students with no marks |
| **Parse and clean data** | A messy CSV of marks |
| **Extend existing code** | "Add a check here" (section 11) |

### 12.2 The method: six steps, out loud
1. **Restate** the problem in your own words.
2. **Ask questions:** the inputs, can the list be empty, negative numbers, what to do on bad data?
3. **Give a simple plan first.** "I'll loop through, add up the valid marks, and collect problems. Then I'll improve it."
4. **Write it in small steps**, narrating. Simple and correct beats clever and broken.
5. **Test it:** a normal example, then the edges.
6. **Say what you'd improve:** speed, names, more tests.

**If you get stuck:** "Here's what I've tried and what I think. I'm stuck on ___. Could I get a hint?" "Together" means they expect to help.
**Reading an error:** read the **last line** of a Python traceback first. It names the error and message. The lines above show where.
**Other habits:** ask which language they prefer, and if it's free choice pick the one you write fastest. If you want to look something up (or use an AI tool), **ask first**. Never do it secretly. If you don't understand a word, say so.

### 12.3 Your edge: the edge-case checklist
Before you say "done", run through this list out loud:
- **Empty** input, **one** item, **duplicates**
- **Zero** and **negative** numbers
- **Boundaries**: just below, at, just above the limit
- **Ties** (same score, same count)
- **Wrong type** or missing key
- **Case, spaces, punctuation** (messy text)
- **Very large** input

**For grading-flavoured problems, add:** marks above the maximum or below zero, half marks, a question with no answer, two answers for one question, answers out of order, blank pages, a total maximum of zero (division by zero).

### 12.4 A talk-aloud example (invented)
> **Them:** Given a list of questions with max marks and awarded marks, return the total and flag invalid ones.
> **You:** So each item has a question number, max, and awarded. I return total awarded, total max, and a list of problems. Can awarded be above max, or negative? Should an invalid mark count as zero or stop everything?
> **Them:** Flag it and count it as zero.
> **You:** OK. I'll loop through, add each max to the max total, and if awarded is outside 0 to max I record a problem and skip adding it. *(types it, see 13.3)* Let me test: a normal paper, an empty list, and one mark above max. Also, if I turn this into a percentage I need to guard against a max total of zero.

### 12.5 If it becomes a design question: "grade a whole class of 60 sheets"
This is a **reasoned design**, not a description of their system. Use it as a way to think.

**Clarify first:** how many sheets at once, how long can the teacher wait, what happens if some fail, are results shown as they arrive?

**A sensible pipeline:**
1. **Deduplicate uploads** by file fingerprint (SHA-256). You already do this in RCA Copilot's [gate.py](backend/app/ingestion/gate.py). Re-uploading the same sheet shouldn't be graded or billed twice.
2. **Queue the work** and process with **bounded concurrency** (say 10 at a time), so the model API isn't flooded and you don't get rate-limit (429) errors.
3. **Retry temporary failures** with growing delays, like `_with_backoff` in [model_gateway.py](backend/app/agent/model_gateway.py). Give up cleanly on permanent ones.
4. **Validate every model answer in code**, never trusting it: marks clamped to 0..max, the parts add up to the total, every question appears exactly once, the JSON matches the schema.
5. **Anything uncertain goes to a "needs review" list** for the teacher instead of being silently graded.
6. **Save results in one batch, atomically**, and **never overwrite a teacher's edit** (the "human wins" rule from your patch engine).
7. **Show progress** as work completes (you built live progress with SSE).
8. **Log cost, latency and errors** per request and per institute.

**Code sketches (not run, so check them before relying on them):**
```python
import asyncio

async def grade_all(sheets, grade_one, limit=10):
    sem = asyncio.Semaphore(limit)              # at most `limit` at a time
    async def run(sheet):
        async with sem:
            return await grade_one(sheet)
    return await asyncio.gather(*(run(s) for s in sheets), return_exceptions=True)
```
```python
def clean_mark(awarded, max_marks):
    """Clamp a model's mark into 0..max and say whether it needed fixing."""
    fixed = min(max(awarded, 0), max_marks)
    return fixed, fixed != awarded
```
```sql
-- needs a unique constraint on (sheet_id, question_no)
INSERT INTO marks (sheet_id, question_no, awarded, source)
VALUES (1, 3, 4, 'AI')
ON CONFLICT (sheet_id, question_no)
DO UPDATE SET awarded = EXCLUDED.awarded, source = EXCLUDED.source
WHERE marks.source <> 'TEACHER';          -- a teacher's edit is never overwritten
```
**Say:** "One batch write is far cheaper than one query per row. And the `WHERE` on the update is how the database itself enforces 'teacher wins'."

### 12.6 If it's a debugging problem
1. **Reproduce** it (run it, see the error or wrong output).
2. **Read the last line** of the error, then the line number.
3. **Form a guess** and say it. "I think the loop skips an item because we're removing while iterating."
4. **Check with a tiny example** or a `print`.
5. **Fix the smallest thing**, then re-run the original failing case and an edge case.
6. **Say how you'd prevent it:** a test.

### 12.7 If it's a testing problem
Write tests for: a normal case, an empty case, the **three boundary values** (just below, at, just above), a wrong-type case, and a "should raise or flag" case. Use `pytest.mark.parametrize` to list cases compactly (13.5).

---

## 13. Practice set (type each one yourself)

Don't copy and paste. **Type each from scratch and run it**, talking out loud. Items marked ✓ were run and checked earlier in this session. Items marked ◇ I wrote to the same standard but did not run, so run them yourself.

### 13.1 Count words ✓
```python
def word_counts(text):
    counts = {}
    for word in text.lower().split():
        word = word.strip(".,!?;:\"'()")
        if word:
            counts[word] = counts.get(word, 0) + 1
    return counts

print(word_counts("The cat. The dog!"))   # {'the': 2, 'cat': 1, 'dog': 1}
```
Edges: empty string → `{}`; only punctuation → `{}`.

### 13.2 Two numbers that add to a target ✓
```python
def two_sum(nums, target):
    seen = {}  # value -> index
    for i, n in enumerate(nums):
        need = target - n
        if need in seen:
            return [seen[need], i]
        seen[n] = i
    return None

print(two_sum([2, 7, 11, 15], 9))   # [0, 1]
print(two_sum([3, 3], 6))           # [0, 1]
print(two_sum([1, 2], 10))          # None
```
Idea: don't check every pair (slow). Remember what you've seen in a dictionary and look up the partner you need.

### 13.3 Score a paper ✓ (matches their domain)
```python
def score_paper(answers):
    total = 0
    max_total = 0
    problems = []
    for a in answers:
        q, mx, got = a["q"], a["max"], a["awarded"]
        max_total += mx
        if got < 0 or got > mx:
            problems.append(f"Q{q}: awarded {got} is outside 0..{mx}")
            continue
        total += got
    return total, max_total, problems

def percentage(total, max_total):
    if max_total == 0:
        return 0.0
    return round(100 * total / max_total, 1)

paper = [{"q": 1, "max": 5, "awarded": 4},
         {"q": 2, "max": 3, "awarded": 4},
         {"q": 3, "max": 2, "awarded": 2}]
print(score_paper(paper))      # (6, 10, ['Q2: awarded 4 is outside 0..3'])
print(score_paper([]))         # (0, 0, [])
print(percentage(6, 10))       # 60.0
print(percentage(0, 0))        # 0.0
```
Ask: should an invalid mark count as zero or stop everything? Can marks be half marks?

### 13.4 Your own three problems ✓ (fixed and tested)

**Top-k most frequent.** The bug in your version: `if k >= len(items): return items` returns the raw list. `["a","a","b"]` with `k=5` should give `['a','b']`.
```python
from collections import defaultdict

def top_k_frequent(items: list[str], k: int) -> list[str]:
    if k <= 0:
        return []
    counts = defaultdict(int)
    for x in items:
        counts[x] += 1
    ranked = sorted(counts.items(), key=lambda p: (-p[1], p[0]))
    return [word for word, _ in ranked[:k]]
```
Say: "Count each word, sort by count descending then word ascending, take k. That's O(n + u log u) with u distinct words. For small k, `heapq.nsmallest(k, counts.items(), key=...)` gives O(n + u log k)." Note `Counter(items).most_common(k)` breaks ties by first appearance, so you still need the `sorted` key for alphabetical ties. Also don't name a variable `map`, it hides Python's built-in `map`.

**TTL cache.** Your logic was right. A cleaner shape:
```python
class TTLCache:
    def __init__(self):
        self.store = {}  # key -> (value, expires_at)

    def set(self, key, value, ttl, now):
        self.store[key] = (value, now + ttl)

    def get(self, key, now):
        entry = self.store.get(key)
        if entry is None:
            return None
        value, expires_at = entry
        if expires_at <= now:
            del self.store[key]
            return None
        return value

    def purge(self, now):
        dead = [k for k, (_, exp) in self.store.items() if exp <= now]
        for k in dead:
            del self.store[k]
        return len(dead)
```
Follow-ups: keys that expire but are never read stay in memory (lazy expiration), so add `purge`. Thread safety: a `threading.Lock`. Size limit: evict least recently used (`OrderedDict`). Use for AI: cache a result by file hash so re-grading the same sheet costs nothing.

**Rate limiter.** The one-character bug: `defaultdict[deque]` (square brackets describe a type) must be `defaultdict(deque)` (parentheses call it).
```python
from collections import defaultdict, deque

class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.request = defaultdict(deque)

    def allow(self, institute_id: str, timestamp: float) -> bool:
        if self.max_requests <= 0:
            return False
        q = self.request[institute_id]
        while q and timestamp - q[0] >= self.window_seconds:
            q.popleft()
        if len(q) < self.max_requests:
            q.append(timestamp)
            return True
        return False
```
Tests:
```python
rl = RateLimiter(2, 10)
assert rl.allow("a", 0) is True
assert rl.allow("a", 1) is True
assert rl.allow("a", 2) is False       # third request inside the window
assert rl.allow("b", 2) is True        # another institute is counted separately
assert rl.allow("a", 10) is True       # the t=0 request is exactly 10s old, so it expired
assert rl.allow("a", 10.5) is False    # window holds t=1 and t=10, so full
assert rl.allow("a", 11) is True       # t=1 is exactly 10s old, so it expired
assert RateLimiter(0, 10).allow("a", 0) is False
```
Say: "A queue of recent request times per institute. Drop times older than the window, allow if fewer than the limit remain. Each timestamp is added once and removed once, so it's O(1) amortized. Rejected requests aren't recorded. Assumptions: timestamps never go backwards, and queues for institutes that stop calling stay in memory. Alternatives: fixed window (simple, allows bursts at edges), token bucket (smooth refill)." Your project has a production version: [routes.py `_rate_limit`](backend/app/api/v1/routes.py) and [rate_limiter.py](backend/app/agent/rate_limiter.py).

### 13.5 Four "find the bug" snippets ✓
**A: the average.**
```python
def average(marks):
    return sum(marks) / len(marks)         # empty list: ZeroDivisionError
```
Fix: `if not marks: return 0` (and say what an empty list should mean).

**B: the last n items (off by one, plus a trap).**
```python
def last_n(items, n):
    return items[len(items) - n - 1:]      # buggy: returns n + 1 items
def last_n(items, n):                      # correct
    return items[max(len(items) - n, 0):]
```
The "obvious" fix `items[-n:]` is **wrong when n is 0**, because `-0` is `0` and it returns the whole list.

**C: removing while looping.**
```python
def remove_failed(scores):
    for s in scores:
        if s < 35:
            scores.remove(s)               # makes the loop skip the next item
    return scores
def remove_failed(scores):                 # fix: build a new list
    return [s for s in scores if s >= 35]
```

**D: the shared default list.**
```python
def add_tag(tag, tags=[]):                 # the [] is created once and shared by every call
    tags.append(tag)
    return tags
def add_tag(tag, tags=None):               # fix
    if tags is None:
        tags = []
    tags.append(tag)
    return tags
```

**Writing a test:**
```python
import pytest

def is_valid_mark(got, mx):
    return 0 <= got <= mx

@pytest.mark.parametrize("got, expected", [
    (-1, False),   # just below the lowest
    (0, True),     # lowest
    (1, True),
    (4, True),
    (5, True),     # highest
    (6, False),    # just above the highest
])
def test_is_valid_mark(got, expected):
    assert is_valid_mark(got, 5) == expected
```
Say: "I test just below, at, and just above each boundary. That's where bugs live." Run with `python -m pytest`.

### 13.6 Two more in their style ◇
**Keyword rubric grading** (a toy version of "match rubric points"):
```python
def grade_by_keywords(answer, rubric):
    """rubric: list of (keywords, marks). Award marks if any keyword appears."""
    text = answer.lower()
    awarded, matched = 0, []
    for keywords, marks in rubric:
        if any(k.lower() in text for k in keywords):
            awarded += marks
            matched.append(keywords[0])
    return awarded, matched

rubric = [(["sunlight", "light"], 1), (["chlorophyll"], 1), (["glucose"], 2)]
print(grade_by_keywords("Plants use sunlight and chlorophyll", rubric))   # (2, ['sunlight', 'chlorophyll'])
```
Improve it out loud: "light" also matches "slightly", so use whole-word matching with `re`; synonyms; spelling mistakes; negation ("not glucose").

**Rank students:**
```python
from collections import defaultdict

def rank_students(rows):                   # rows: [(name, score), ...]
    totals = defaultdict(int)
    for name, score in rows:
        totals[name] += score
    return sorted(totals.items(), key=lambda p: (-p[1], p[0]))

print(rank_students([("Asha", 18), ("Ravi", 12), ("Asha", 20)]))   # [('Asha', 38), ('Ravi', 12)]
```

### 13.7 SQL ✓
Imagine `students(id, name)` and `marks(student_id, exam, score)`.
```sql
-- Average score per student, highest first
SELECT s.name, AVG(m.score) AS avg_score
FROM students s JOIN marks m ON m.student_id = s.id
GROUP BY s.id, s.name
ORDER BY avg_score DESC;

-- Students with NO marks at all (LEFT JOIN, then keep the unmatched)
SELECT s.name
FROM students s LEFT JOIN marks m ON m.student_id = s.id
WHERE m.student_id IS NULL;

-- Highest score in each exam
SELECT exam, MAX(score) FROM marks GROUP BY exam ORDER BY exam;
```
`JOIN` keeps only matches; `LEFT JOIN` keeps every student even with no marks. `GROUP BY` collapses rows into groups so `AVG` and `MAX` work per group.

---

## 14. Python cheat sheet for a C/C++ person

### 14.1 C++ to Python
| C++ | Python |
|---|---|
| `vector<int>` | `list` (`[1, 2, 3]`) |
| `unordered_map<K,V>` | `dict` (`{}`) |
| `unordered_set<T>` | `set` |
| `queue` / `deque` | `collections.deque` (`append`, `popleft`) |
| `priority_queue` | `heapq` (min-heap; push negatives for max) |
| `pair<A,B>` | a tuple `(a, b)` |
| `sort(v.begin(), v.end(), cmp)` | `sorted(v, key=...)` or `v.sort(key=...)` |
| `for (int i = 0; i < n; i++)` | `for i in range(n):` |
| `for (auto x : v)` | `for x in v:` |
| `cin`/`cout` | `input()` / `print()` |
| `nullptr` | `None` (compare with `is None`) |
| `struct` / `class` | `class` with `__init__(self, ...)` |

### 14.2 The tools you just learned, plus a few more
| Tool | Example | What it does |
|---|---|---|
| `dict.get` | `d.get(k, 0)` | Read a key, with a default if missing |
| `defaultdict` | `defaultdict(int)`, `defaultdict(list)`, `defaultdict(deque)` | A dict that creates a missing entry for you. **Careful:** just reading `d[k]` creates it |
| `Counter` | `Counter(words).most_common(3)` | Counts items in one line |
| `deque` | `q.append(x)`, `q.popleft()` | Fast queue from both ends |
| `sorted` with `key` | `sorted(d.items(), key=lambda p: (-p[1], p[0]))` | Sort by count descending, then name ascending. A tuple key sorts by the first item, then the second |
| `lambda` | `lambda p: p[1]` | A tiny unnamed function |
| list comprehension | `[x for x in xs if x >= 35]` | Build a list in one line |
| `enumerate` | `for i, x in enumerate(xs):` | Index and value together |
| `zip` | `for a, b in zip(xs, ys):` | Walk two lists together |
| `any` / `all` | `any(k in text for k in keywords)` | True if any/all conditions hold |
| slicing | `xs[:3]`, `xs[-2:]`, `xs[::-1]` | First 3, last 2, reversed |
| f-strings | `f"Q{q}: {got}/{mx}"` | Put values in text |
| `with open(...)` | `with open(p) as f:` | Open a file and close it for you |
| `try / except` | `except ValueError:` | Handle an error |
| `heapq` | `heapq.nsmallest(k, items, key=...)` | The k smallest, without a full sort |
| type hints | `list[str]`, `int \| None` | Documentation for readers and tools (not enforced) |

### 14.3 Gotchas that bite
- **Indentation is the syntax.** Use 4 spaces.
- **`[]` vs `()`.** `defaultdict[deque]` is a *type description*; `defaultdict(deque)` *creates* one. That was your bug.
- **`is` vs `==`.** `is None` for None; `==` for values.
- **Mutable default arguments** (`def f(x, items=[])`) are shared between calls.
- **Removing from a list while looping over it** skips items.
- **`xs[-n:]` when n is 0** returns the whole list.
- **`/` vs `//`.** `7 / 2` is `3.5`; `7 // 2` is `3`.
- **Copying:** `b = a` makes both names point at the same list. Use `list(a)`, `a[:]` or `copy.deepcopy(a)`.
- **`sorted()` returns a new list; `.sort()` changes the list in place and returns `None`.**
- **Strings are immutable.**
- **Truthiness:** `if not items:` is true for an empty list, an empty string, `0` and `None`.

---

## 15. Question bank (79 questions with answers)

Answers are short on purpose. Put them in your own words. "(Section X)" points to the full material.

### A. About you and the role
1. **Tell me about yourself.** Section 4.1.
2. **Why this internship?** Section 4.2.
3. **Why Saraswati?** "Teachers keep the final decision and the AI flags what it's unsure about. That's a trust problem I've been building around. And it's a real classroom problem, not a demo." Add one true detail from the site.
4. **Strengths?** "Logic, careful testing, finishing and shipping, and honest write-ups of what works and what doesn't."
5. **Weaknesses?** "I'm newer to Python's built-in tools and to backend frameworks. I'm closing that by typing practice problems and reading my own projects' code." (True.)
6. **How do you learn something new?** "I learned `defaultdict`, `deque` and `sorted` with a key function in a day by solving three problems and then testing their edge cases."
7. **Availability, hours per week, duration?** *Have your real answer ready*: your class timetable, hours per week, how many months, remote is fine.
8. **Expectations on pay?** *Have your honest answer ready.* A safe form: "I'm flexible. I mainly want to learn and contribute. What's the range for this role?"
9. **Where do you want to be in three years?** One honest sentence: building reliable AI products, getting stronger at backend and systems.
10. **Tell me about working in a team.** Suraksha: a team of four at a hackathon, you built the core, teammates covered screens and content. Say what you did and what they did, only as far as you know.

### B. Honesty and process
11. **How much of this did you write yourself?** Section 1. Say what you directed, reviewed and can explain.
12. **How do you use AI to build?** Section 7.5. "Spec first, a plan, small tasks with written rules, other AI sessions kept apart on their own worktrees with written handoffs, and I review and merge everything. Then I test by hand."
13. **How do you check AI-written code?** Diffs, compiler and type checker, tests and CI, running it, parity tests (Suraksha), reading the data directly (WatchMark), and testing on a real phone with a real inbox, which found the Jio false flags (Suraksha, section 7.5).
14. **A time AI-written code was wrong?** WatchMark: watch progress never saved because a SQL update compared an integer to a date string. Found by reading the database, not the UI.
15. **A mistake you made?** Pick a true one: the tests you let go stale (WatchMark), or the training-data leak (Suraksha), if it was yours.
16. **How do you take feedback?** A true short answer: "I ask for the reason, try the change, and tell them what happened."
16a. **Describe your workflow with AI agents.** The spoken version in section 7.5.
16b. **How do you stop several AI agents clashing?** Each gets its own git worktree and branch, a written handoff with its scope and rules, and the instruction "do not merge into main". Small commits with an honest co-author line. I review and merge.
16c. **Tell me about a time you rejected an AI's work.** Example 2 in section 7.5: the retrain candidate that failed three of my pre-written rules, so I kept the old model.
16d. **What does "spec-first" mean to you?** Start from the problem specification, turn it into an acceptance matrix, and audit the app against that matrix, not against what already exists.
16e. **Walk me through how you built RCA Copilot.** The 30-second version in section 5.12, then offer the steps.
16f. **How long did it take, and why is the git history short?** Use true dates: the blueprint is dated 4 November (a "48-hour plan"), the demo videos 5 November, the history backup starts 14 November and the public repo 29 November. Then give the true reason the history is short (Check 4 in section 1).
16g. **A design mistake you corrected?** D-07: the browser sent the whole form with every message, which risked lost edits and spoofed context. The server now holds the draft, with version numbers. Or D-02: a checkbox isn't an e-signature, so signing became re-authentication bound to a hash of the record.
16h. **How did you keep the AI agent on spec?** One module at a time, the blueprint section as its brief, the acceptance tests as the definition of done, and me reviewing and running it. (Only if that's how it went.)
16i. **What would you do differently?** Build an evaluation set of 20 to 30 sample documents earlier, to measure AI quality automatically instead of by eye, and do the regulatory research before the first build so the CAPA definitions were right from the start.

### C. RCA Copilot
17. **What does it do?** The 30-second pitch.
18. **Walk me through the architecture.** Browser (React) → FastAPI → ingestion (no AI) → LangGraph workflow → Groq → writer validates and patches → PostgreSQL, with live events streamed back. Draw it.
19. **Why not one big prompt?** All-or-nothing and hard to validate. Steps give focused prompts and schemas, progressive filling, and a failure keeps earlier work.
20. **What is LangGraph and why use it?** A library for workflows drawn as a graph. Clear routing, parallel branches, saved state.
21. **How do you stop the AI making things up?** Citations or "inferred"; identifiers must appear in the source or are deleted; schema validation; a human reviews. "I can't prevent every mistake, I make them visible and checkable."
22. **What if the AI returns broken JSON?** Pydantic validates; one repair attempt; then the step fails softly with a Retry button.
23. **What is prompt injection and how do you handle it?** Text in a document that tries to give orders. Wrapped as quoted data, the prompt says never to follow it, and, more importantly, the AI *can't* confirm, sign or close gaps because the code forbids it.
24. **Why does ingestion not use AI?** Repeatable, testable, stable citation IDs.
25. **Why rules and AI for missing evidence?** Rules are consistent. AI adds case-specific items but can't mark them high priority.
26. **Why is the root cause always "most likely"?** Regulators allow it, and only a qualified person confirms.
27. **Two people edit at once?** Version numbers, 409 conflict, "keep mine / use new", row lock.
28. **How does undo work?** Every change stores old values. Undo is a new inverse patch, so history is never erased.
29. **Why is the audit trail tamper-evident?** Hash chain: each row's hash includes the previous one. `verify_chain` finds the first break.
30. **What makes signed records immutable?** App code, database triggers, and a database user with update/delete revoked.
31. **What does an idempotency key do?** A retry or double-click returns the original result instead of signing twice.
32. **Why a JSON draft but tables for the final record?** The draft is edited constantly and changes shape. The ledger needs fixed structure and immutability.
33. **Why threads instead of async?** The async Postgres driver can't use Windows' event loop, and threads let two AI calls run in parallel.
34. **Why SSE, and why `fetch` and not `EventSource`?** One-way updates over plain HTTP; `EventSource` can't POST.

### D. WatchMark
35. **Why Rust and Tauri?** Small download (4.6 MB installer), local-first, and you wanted to learn desktop engineering. Say it only if true.
36. **The GPU story.** 70% → 0–1% by removing a blur-heavy animation. Measure, find, change one thing, re-measure. One laptop, indicative.
37. **What is an HTTP Range request?** A player asks for part of a file; the server answers 206 Partial Content (or 416 if invalid).
38. **How is VLC control secured?** `127.0.0.1` only and a random 16-character password per session.
39. **About the tests?** "About 90 unit tests. On my develop branch they currently don't compile, and fixing that is on my list."

### E. Suraksha
40. **Why a small model?** 1.6 MB, offline, explainable.
41. **Why on-device?** Privacy and patchy internet.
42. **How did you evaluate?** Held-out sets, a group-aware split, 95% bootstrap intervals, and an honest note on which numbers are optimistic.
43. **What does a bootstrap interval tell you?** How much the score would wobble on a different sample of the test set.
44. **Tell me about the leak.** An earlier model was trained on 1,184 messages by mistake; scores were flattered; the repo has a leak checker and a clean blind set. (Only if true for you.)
45. **A trade-off you made?** Retraining after live-phone false alarms: false alarms rose from 0.8% to 1.6%, problem cases fell to zero.

### F. AI grading (their world; these are reasoned answers, not their implementation)
46. **How would you grade a handwritten answer with AI?** Clean the image → read it (OCR or a vision model) → match each answer to its question number → compare with the rubric points and return structured output (points matched, marks, confidence, where on the page) → **code validates** (marks within 0..max, parts add up) → low confidence goes to the teacher → the teacher's edits are stored and never overwritten.
47. **How do you decide what to flag for the teacher?** A model's own confidence alone isn't reliable. Combine signals: reading quality, ambiguous rubric match, disagreement between two runs, crossed-out text. Calibrate the threshold on teacher-marked examples, balancing missed errors against teacher workload.
48. **How do you measure whether the AI grades well?** A set of sheets with teacher marks; agreement overall and per question type, subject and handwriting quality; confidence intervals; re-run on every prompt change to catch regressions. (This is your Suraksha method.)
49. **How do you make reruns consistent?** Low temperature, a strict output schema, a clear rubric, versioned prompts, caching by file hash, and comparing reruns.
50. **How do you cut cost per sheet?** Smaller images, token limits, a cheaper model for easy parts, avoiding wasteful retries, caching, and **measuring** cost per route and per institute first.
51. **A student answers Q5 before Q2.** Map by the question label on the page, not page order. Make the model output the question id for each answer. Check every question appears exactly once, and flag missing or duplicates.
52. **Crossed-out work and diagrams?** Tell the model to ignore crossed-out text; treat diagrams as lower confidence and flag them.
53. **A teacher disagrees with a mark.** The teacher's edit wins and a re-run never overwrites it. Log the change, and use it as feedback data.
54. **How do you handle student privacy (DPDP)?** Collect the minimum, role-based access, deletion on request, keep raw images out of third-party logs. Suraksha's on-device and opt-in design shows the mindset. (You're not a lawyer; say so.)

### G. Break-it and what-if
55. **60 sheets uploaded at once?** Section 12.5: dedupe, bounded concurrency, retries with backoff, validation, needs-review list, atomic save, progress.
56. **The model returns a mark above the maximum?** Clamp or reject in code and flag it. Never trust the model's numbers.
57. **The same file is uploaded twice?** Fingerprint (SHA-256) and an idempotency key.
58. **The model times out or returns a 429?** Retry with growing delays and respect the `retry-after` hint; stop on daily limits; fail soft and show a Retry button.
59. **The server restarts mid-run?** RCA Copilot clears abandoned run locks at startup, tells the user, and offers a re-run (`clear_abandoned_runs`).
60. **Two teachers edit the same marks?** Version numbers and conflicts, as in 27.

### H. Concepts
61. **List vs tuple?** A list can change; a tuple can't. Tuples can be dictionary keys.
62. **Dict lookup cost?** About O(1) on average. A `set` membership check too. A list search is O(n).
63. **Big-O of sorting?** O(n log n).
64. **What is a decorator?** A function that wraps another function. `@llm_node("intake")` wraps each AI step with progress events and fail-soft handling.
65. **What is a generator?** A function that `yield`s values one at a time. `run_stream` yields SSE events.
66. **Why not remove from a list while looping?** The loop skips the next item. Build a new list.

### I. QA
67. **How would you test an AI grader?** A golden set of sheets with teacher marks; boundary cases (0, max, just above); messy inputs (blur, rotation, blank pages); regression checks per prompt change; rerun consistency; compare with teacher marks.
68. **What would you test in an "upload answer sheet" feature?** File type and size, blurry or rotated photos, duplicates, the same sheet twice, an interrupted upload, no network, wrong subject, a very large batch.
69. **How do you write a good bug report?** Clear title, exact steps, expected vs actual, device and version, screenshot or recording.
70. **Describe exploratory testing.** No script; learn the product while probing, following hunches, then turning what you find into repeatable checks.

---

## 16. Questions to ask them (pick two or three)

Based on what their site says:
- "Beyond reading the handwriting, what's the trickiest grading problem you're working on, for example answers written out of order, crossed-out work or diagrams?"
- "How does Saraswati decide when to flag a mark for the teacher instead of grading it?"
- "How do you measure whether the AI agrees with teachers, and do teacher corrections feed back into the system?"
- "Which of the coming-soon features, like the question paper generator or the progress tracking, would an intern touch first?"
- "How do code review, mentoring and weekly hours work for remote interns?"
- "What would a good first month look like?"

**Avoid:** asking about pay first, or asking something the website answers in one line.

---

## 17. Plan, logistics and after

### 17.1 A plan for the time you have left
| Time left | Do this |
|---|---|
| **More than 2 hours** | Sections 1–4, then 5–8 (read and say the pitches aloud), then 9–11 once, then **type** the practice set in 13, then drill 15 |
| **About 90 minutes** | Section 1, the pitches in 4–7, 9.3, 12, type 13.3–13.5, questions 1–34 |
| **About 45 minutes** | Section 1, pitches, 12.2, 13.4 (your own three), the questions you fear most |
| **Last 30 minutes** | **Stop studying.** Run `run.bat`, test the demo, test your mic and camera, eat, water, re-read the pitch only |

### 17.2 Logistics checklist
- [ ] **Docker Desktop started**, `run.bat` run, a finished record open in a tab (45 min before)
- [ ] Open the Google Meet link and use **Test your setup** (camera, microphone, speakers)
- [ ] Laptop charged **and plugged in**. Quiet room. Phone on silent. Notifications off
- [ ] Python or a text editor ready, plus a terminal, for the live problem
- [ ] Share **only the browser window** when demoing. `backend/.env` closed. No keys on screen
- [ ] Resume, the three GitHub pages, `mysaraswati.in` and the Play Store listing open in tabs
- [ ] Screenshots from [docs/screenshots](docs/screenshots) ready as a fallback
- [ ] Paper and pen for notes
- [ ] Water nearby. Join 3 to 5 minutes early. The invite also has a dial-in number if your internet drops

### 17.3 During the call
- Smile and say hello. Take a breath before answering.
- It's fine to say "Let me think for a moment."
- Ask them to repeat or clarify if you're unsure.
- Keep answers to about 60–90 seconds, then offer to go deeper.
- Be honest. Think out loud. Ask for hints.

### 17.4 After the call: a short thank-you (send it the same evening)
> Hi Alok, thank you for your time today. I enjoyed talking about [one specific thing] and working through [the problem]. [One sentence on something you learned or would improve.] I'm very interested in helping build and debug Saraswati, and I'm happy to do a small follow-up task if that would be useful. Best, Nikhil

---

## A. Cheat sheet

**One sentence:** *The AI proposes, code validates, a person decides.*

**Seven ideas to remember (RCA Copilot):**
1. Grounding: cite a real source chunk or be labelled inferred.
2. Only the writer changes the record, always as a versioned patch.
3. Human edits always win over the AI.
4. The AI can never confirm, sign or close a gap.
5. Every change is audited in a hash chain, with who and which prompt version.
6. Signing re-checks everything on the server, needs the QP's password, and writes to tables that can't be changed.
7. If the AI fails, the record keeps its last valid state (fail soft).

**RCA Copilot:** React 18, Redux Toolkit, TypeScript, Vite, Tailwind · Python, FastAPI, Pydantic, SQLAlchemy, Alembic · LangGraph · Groq (`gpt-oss-120b` analysis, `gpt-oss-20b` chat) · PostgreSQL 16 in Docker · pdfplumber, pypdfium2, Tesseract · pytest, Vitest · GitHub Actions. Stages: intake → causal → gaps ‖ capa → write → respond. 6M, 3 CAPA types, 12 gap rules, gates G1–G6 plus G7–G9, chunk IDs `D1:p2:b3`, ledger IDs `QMS-RCA-2026-000001`, free plan about 8K tokens/min, about 1–2 minutes per analysis, about 80 backend and 16 frontend tests. Demo logins: `qp@demo.local` (can sign), `investigator@demo.local` (can't sign or defer).

**WatchMark:** Rust, Tauri v2, React 19, TypeScript, SQLite (WAL), TMDB, VLC over local HTTP · about 540 commits · about 11,000 lines Rust, 8,000 TypeScript · 49 commands, 18 migrations · 90 Rust test functions (currently not compiling on `develop`) · idle GPU 70% → 0–1% · 16-character random VLC password, `127.0.0.1` only · 4.6 MB installer.

**Suraksha:** React, Vite, Capacitor (Android), FastAPI, faster-whisper, scikit-learn, PostgreSQL, Vercel · 284 commits, 249 yours · logistic regression on character and word patterns plus 26 signals, 1.6 MB · amber from 0.14, red from 0.61 · final held-out: 1,425 of 1,439 scams (99.0%), 38 of 2,305 genuine flagged (1.6%) · weakest: spoken calls 15 of 22 · APK 15.7 MB, signed · 95% bootstrap (1,000 resamples, families as units).

**test IO:** five-star cycle rating, 10/10 acceptance, 11 of 13 defects approved.

**Saraswati AI (public site):** handwritten answer-sheet grading on a phone · "Trusted by 50+ institutes" · Magic Ink marks on the sheet · reports and WhatsApp sharing · answer keys · lesson plan generator · coming soon: question paper generator, API access, knowledge graph, iOS · free first 10 evaluations, ₹349 + GST for 50 · DPDP Act · English and Hindi · CBSE, ICSE, State boards · "teachers make the final decision".

---

## B. File map

**Backend** (`backend/app/`)
| Path | What it does |
|---|---|
| [main.py](backend/app/main.py) | Creates the FastAPI app, security headers, CORS |
| [api/v1/routes.py](backend/app/api/v1/routes.py) | All URLs: login, sessions, upload, messages (streaming), edit, review, undo, commit, audit |
| [agent/graph.py](backend/app/agent/graph.py) | The LangGraph workflow wiring |
| [agent/runner.py](backend/app/agent/runner.py) | Runs the graph in a thread and streams events |
| [agent/nodes/analysis.py](backend/app/agent/nodes/analysis.py) | The AI steps: intake, causal, gaps, capa, editor, evidence, explain |
| [agent/nodes/writer.py](backend/app/agent/nodes/writer.py) | The gatekeeper: validates proposals and applies them |
| [agent/nodes/context_router.py](backend/app/agent/nodes/context_router.py) | Decides what the user wants (rules first, then LLM) |
| [agent/nodes/respond.py](backend/app/agent/nodes/respond.py) | Builds the chat reply from what was really applied |
| [agent/model_gateway.py](backend/app/agent/model_gateway.py) | The only code that calls Groq: retries, repair, rate limits |
| [agent/rate_limiter.py](backend/app/agent/rate_limiter.py) | Sliding-window token budget |
| [agent/validators/](backend/app/agent/validators) | grounding, guardrails, patch_whitelist |
| [agent/gap_rules.py](backend/app/agent/gap_rules.py) | 12 deterministic evidence-gap rules |
| [agent/capa_policy.py](backend/app/agent/capa_policy.py) | Due-date windows by severity |
| [agent/prompts/](backend/app/agent/prompts) | Versioned prompt files |
| [agent/fake_llm.py](backend/app/agent/fake_llm.py) | Offline stand-in for the AI |
| [ingestion/](backend/app/ingestion) | File gate, PDF/email/text parsing, OCR, chunking |
| [services/patch_engine.py](backend/app/services/patch_engine.py) | The only way the form changes: atomic, versioned, audited |
| [services/commit_service.py](backend/app/services/commit_service.py) | Signing and the single-transaction commit |
| [services/gates.py](backend/app/services/gates.py) | Sign-off rules G1–G6 |
| [services/audit_service.py](backend/app/services/audit_service.py) | Hash-chained audit log |
| [services/review_service.py](backend/app/services/review_service.py) | Confirm, reject, resolve, defer |
| [services/draft_store.py](backend/app/services/draft_store.py) | Sessions, drafts, run lock |
| [schemas/](backend/app/schemas) | Shapes of the form, API and vocabularies; [registry.py](backend/app/schemas/registry.py) is the field whitelist |
| [models/tables.py](backend/app/models/tables.py) | Database tables |
| [core/security.py](backend/app/core/security.py) | Password hashing, JWT, roles, lockout |
| [tests/](backend/app/tests) | pytest suite |
| [alembic/](backend/alembic) | Database migrations, including the immutability triggers |
| [scripts/init_db.py](backend/scripts/init_db.py) | Sets up the database, restricted role, demo users |

**Frontend** (`frontend/src/`)
| Path | What it does |
|---|---|
| [App.tsx](frontend/src/App.tsx) | Page layout: form plus copilot |
| [app/thunks.ts](frontend/src/app/thunks.ts) | All the "do something with the server" logic |
| [app/store.ts](frontend/src/app/store.ts) | The Redux store |
| [features/copilot/](frontend/src/features/copilot) | Chat panel, SSE client, chat state |
| [features/rca/](frontend/src/features/rca) | The form sections, patch logic, form state |
| [features/session/](frontend/src/features/session) | Login and session state |
| [api/client.ts](frontend/src/api/client.ts) | Wrapper around `fetch` with auth and errors |
| [test/rca.test.tsx](frontend/src/test/rca.test.tsx) | Frontend tests |

**Root:** [README.md](README.md) · [docker-compose.yml](docker-compose.yml) (Postgres) · [run.bat](run.bat) / [stop.bat](stop.bat) · [.env.example](.env.example) · [.github/workflows/ci.yml](.github/workflows/ci.yml)

---

*You have real, checkable work: three shipped projects, public write-ups that admit how they were built, and a QA record. They aren't looking for someone who knows everything. They're looking for someone honest, curious, careful and easy to work with. Be that for 45 minutes.*
