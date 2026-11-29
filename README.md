# Tarqiya

**An agentic AI-based system for faculty promotion at the University of Sharjah.**
Senior design project, College of Computing and Informatics, Computer Science Department.

Team: Amira Khezzar (project lead), Khadidja Nemmar, Hasna Imad, Mira Almekhlafi. Supervisor: Dr. Bouziane Brik.

Tarqiya (Arabic for *promotion*) helps the university review a faculty member's promotion application. The applicant
builds a dossier in a web application. The system reads the uploaded documents locally, checks eligibility against the
promotion policy with rules, and three AI agents (Research, Teaching, Service) assess the dossier with a committee of
three language models. Every score cites its evidence. The Head of Department and the Dean review the report, the
Chancellor's Office agent shortlists and invites external referees, and the Chancellor's Office releases the result.
**The system prepares and recommends; people make every decision.**

> Everything in this repository is code and configuration. The data (accounts, applications, results) lives in a
> PostgreSQL database and is never stored here. The online environment holds fictional data only.

---

## Contents

- [How the review works](#how-the-review-works)
- [Technologies](#technologies)
- [What is in each folder](#what-is-in-each-folder)
- [Getting started](#getting-started)
- [Configuration (.env)](#configuration-env)
- [Useful commands](#useful-commands)
- [Tests](#tests)
- [Changing the database](#changing-the-database)
- [Security notes](#security-notes)
- [Limitations](#limitations)

---

## How the review works

```
Applicant ─► Document readers ─► Eligibility checker ─► Research / Teaching / Service agents ─► Report Builder
             (local OCR, rules)   (policy rules)          (each a committee of 3 LLMs)           (one report)
                                        │ not eligible
                                        └──► back to the applicant

─► Head of Department ─► Dean ─► Chancellor's Office agent ⇄ Chancellor ─► referees ─► result (pass / fail only)
   (person)              (person)  (shortlists and invites)   (person)      (grade papers)
```

| Step | What happens | Uses an LLM? |
| --- | --- | --- |
| Dossier | The applicant fills 12 sections (0 to 11) and uploads evidence during a submission window. | No |
| Document readers | Text PDFs are read with pdfplumber, scans with RapidOCR, all on our own server. Rule-based readers turn the text into form fields that the applicant checks. | No |
| Eligibility checker | Time in rank, years at the university, the submission window, documents, doctorate, Scopus evidence. | No |
| Research agent | Rules count papers against the policy minimums. The committee judges field fit and unclear authorship. | Committee of 3 |
| Teaching agent | Scores Appendix E (10 items, 30 points, pass mark 24). | Committee of 3 |
| Service agent | Scores Appendix F (5 items, 10 points, pass mark 8). | Committee of 3 |
| Report Builder | Combines the verdicts into one evidence-linked report and recomputes the overall result. | No |
| Head of Department, Dean | Approve the case or return it with the sections to revise. Scores can be changed with a reason. | People |
| Chancellor's Office agent | Searches OpenAlex, removes conflicts of interest, ranks field fit, checks ORCID, shortlists up to 10 referees and sends the invitations. | One LLM for ranking |
| Referees | Accept by a signed email link, grade each paper anonymously. At least 3 reports; pass mark 75% (Associate) or 80% (Full). | No |
| Result | The Chancellor's Office releases it. The applicant sees pass or fail only. | People |

**The committee of language models.** gpt-oss-120b and qwen3.8-27b (on Groq) and Gemini 3.6 Flash (Google) receive the
same evidence and answer independently. The score is the median. Every score must cite evidence records, which the
engine verifies. Disagreement, missing models and doubtful claims raise flags for a person.

---

## Technologies

| Part | Technology |
| --- | --- |
| Language | Python 3.12 |
| Front end | Streamlit (role-based pages, University of Sharjah theme), hosted on Streamlit Community Cloud |
| Agent workflow | LangGraph, with human approval gates and a PostgreSQL checkpointer (a case can wait days and resume) |
| LLM access | LangChain (langchain-groq, langchain-google-genai) and Pydantic for structured, validated answers |
| Language models | gpt-oss-120b and qwen3.8-27b on Groq, Gemini 3.6 Flash from Google |
| Document reading | pdfplumber, pypdf, pypdfium2; RapidOCR with ONNX Runtime for scans |
| Database | PostgreSQL on Supabase, SQLAlchemy 2, Alembic migrations |
| External data | OpenAlex and ORCID (referee search and verification) |
| Email | SMTP over TLS |
| Security | Argon2id passwords, AES-256-GCM file encryption, HMAC-SHA256 audit chain and signed links |
| Tests | pytest |

---

## What is in each folder

```
Tarqiya/
├── app/                  the website's entry point (Home.py)
├── tarqiya/              the application itself (one Python package)
│   ├── assistant/        the applicant assistant (chat box)
│   ├── auth/             passwords, login sessions, roles
│   ├── db/               database tables, connection, seed data, audit seals
│   ├── dossier/          the applicant's form as logic (sections 0 to 11)
│   ├── extraction/       reading uploaded documents locally
│   ├── rules/            deterministic policy rules (no LLM)
│   ├── ui/               everything the user sees (pages, theme, sidebar)
│   └── workflow/         the agents and the review process (LangGraph)
├── migrations/           history of the database structure (Alembic)
├── tests/                automated tests (pytest)
├── .streamlit/           Streamlit theme and upload settings
├── .devcontainer/        ready-made development container (GitHub Codespaces)
└── b-codespace-end       Khadidja's first prototype of the agent graph (kept for reference)
```

### `app/`
**`Home.py`** is the file you start (`streamlit run app/Home.py`) and the one Streamlit Cloud runs. It sets up the page,
applies the theme, shows the login screen, works out which pages this person may see, and runs the page they choose.
A referee who opens a link from an email goes straight to the referee reply page, with no login. Everything else lives
in `tarqiya/`, so it can be imported and tested.

### `tarqiya/` (the application)

Single files at the top of the package:

| File | Purpose |
| --- | --- |
| `config.py` | Reads settings from `.env` (development) or Streamlit Secrets (online). Enforces TLS for remote databases. |
| `storage.py` | Saves uploaded evidence files, encrypted with AES-256-GCM. |
| `secure_files.py` | Encrypts older files and checks that every stored file is protected and intact. |
| `admin.py` | Command-line account management: create users, set passwords, give roles. |
| `countries.py` | The country list used by the dropdowns. |
| `privacy_audit.py` | Measures what the language models receive (personal identifiers, injection text) without calling any model. |
| `batch_read.py`, `batch_truth.py`, `batch_load.py`, `batch_submit.py` | Evaluation tooling: read the 20 generated test dossiers with the app's own readers, compare with the expected values, load them as drafts, and submit them through the agents. |
| `demo_stage.py` | Prepares ready-made cases for a live demonstration. |

#### `tarqiya/assistant/`
The assistant applicants open from the round button on every page. It grew out of our junior project, PromoAssist.
`tools.py` gathers read-only facts (policy requirements and the applicant's own checklist), `chat.py` turns them into an
answer, and `eval_gaps.py` is the test that checks the assistant reports exactly the section that is missing. It only
reads; it never changes a dossier.

#### `tarqiya/auth/`
`passwords.py` hashes passwords with Argon2id. `service.py` handles login, account lockout, sessions (only a hash of
the session token is stored) and role lookup. No Streamlit code, so it can be tested on its own.

#### `tarqiya/db/`
- `models/`: the database tables, one file per area: `org.py` (colleges, departments, users, roles, sessions),
  `case.py` (the promotion case, documents, status history, degrees and ranks), `research.py`, `teaching.py`,
  `service.py` (the evidence entries), `assessment.py` (agent runs, scores, claims, flags, reports, gate decisions),
  `referees.py` (researcher profiles, shortlists, invitations, referee reports), `reference.py` (the policy as data:
  criteria, caps, rubrics, journal rankings, dropdown lists) and `audit.py` (the append-only audit log).
- `enums.py`: fixed lists such as case statuses and roles, stored as PostgreSQL enum types.
- `session.py`: how pages and agents open a database connection.
- `seed.py`: loads the policy criteria, rubrics, dropdown lists and the test accounts. Safe to run again.
- `seal.py`: tamper evidence. Each audit entry is sealed with HMAC-SHA256 over its content and the previous seal, which
  forms a chain; each model's score has its own seal. `python -m tarqiya.db.seal verify` checks the chain.
- `base.py`: shared base class, naming conventions and column helpers.

#### `tarqiya/dossier/`
The applicant's form as logic, not screens. One module per section (`section0.py` to `section11.py`); the larger
sections are folders with one module per entry type: `section5/` (research: papers, books, conferences, funded projects,
patents, awards, Scopus evidence, journal classification), `section6/` (teaching: courses, peer observations, student
satisfaction, curriculum, advising, course files, innovation, supervision, development) and `section7/` (service:
committees, administrative positions, workshops, trainings, policy contributions, community service). Each module
loads, validates and saves its data and writes a before/after entry in the audit log. `documents.py` attaches evidence
files and `doc_entries.py` saves entries read from documents. The pages and the tests both use this code.

#### `tarqiya/extraction/`
Reads uploaded documents **on this machine**: no model, no tokens, nothing leaves the server.
`local_read.py` reads PDF text with pdfplumber and scans with RapidOCR. The `rule_*.py` files turn the text of each kind
of document (degree certificates, letters, reports, papers) into form fields with fixed rules. `teaching_docs.py` and
`student_evaluation.py` read the Section 6 reports and check what comes back. `entry_docs*.py` handle the
"one document = one entry" evidence types.

#### `tarqiya/rules/`
Deterministic policy rules, with no language model: `eligibility.py` (the eligibility checks, also used for the live
preview in Section 0), `research.py` (counting papers, journal classes and caps) and `referees.py` (dates, reminders,
replacements and the referee pass mark). Plain functions, easy to test and to explain.

#### `tarqiya/ui/`
Everything the user sees. `theme.py` (colours and styling), `shell.py` (role-based page list and the sidebar with the
dossier navigator), `auth.py` (login screens and the session cookie), `cache.py` (a per-session cache, because the
database is far away), `assistant_box.py` (the chat button), `referee_reply.py` (the page referees reach from an
email) and `report_view.py` (how the reviewer's report is laid out). `views/` holds one file or folder per page:
the dashboard, the "How Tarqiya works" page, the dossier sections (`section0.py` to `section11.py`, with tabs in
`section5/`, `section6/`, `section7/`), the Reviews page for the Head and the Dean, and the referee-selection page for
the Chancellor's Office. `assets/` holds the university logo.

#### `tarqiya/workflow/`
The agents and the process that connects them.

| File | Purpose |
| --- | --- |
| `graph.py` | The LangGraph workflow: eligibility, the three agents in parallel, the Report Builder, the Head and Dean gates, and the referee stage. |
| `review_service.py` | The only door between the pages and the agents: start a review, resume after a decision, read the status. Runs the graph in the background. |
| `nodes/` | **One file per agent**: `eligibility.py`, `research.py`, `teaching.py`, `service.py`, `report.py`, `chancellor.py`. Each exposes `run(state)`. |
| `rubric.py` | The scoring engine shared by the Teaching and Service agents: the committee, the median, range checks, caps and verdicts. |
| `llm.py` | The one place where language models are created (keys, models, rate-limit handling). |
| `retry.py` | How long to wait when a model provider says its per-minute limit is reached. |
| `verify.py` | Checks that every claim an agent makes cites records that exist in the evidence it was given. |
| `guard.py` | Protections for text sent to a model: removing personal details and detecting instruction-like text (prompt injection). |
| `schemas.py` | The data shapes every agent must return, and the state that travels through the graph. |
| `persist.py` | Saves an agent's result into the database. |
| `scholarly.py` | OpenAlex and ORCID lookups (research metrics and referee candidates). |
| `outreach.py` | Referee outreach: invitation emails over SMTP, reminders, replacements, reading returned reports. |
| `referee_links.py` | Signed, expiring accept / decline / grading links. |
| `referee_view.py`, `referee_result.py` | What the referee-selection page reads, and the final result once enough reports are in. |
| `tools.py` | Developer helpers (`demo`, `draw`, `setup-db`, `review-demo`). |

### `migrations/`
The history of the database structure, managed by Alembic. Each file in `versions/` is one numbered change: `0001`
creates the schema, later files add columns, referee verification, model opinions, tamper evidence and more ranks.
`alembic upgrade head` builds a new database or brings an old one up to date. `env.py` connects Alembic to the models.

### `tests/`
The automated tests, run with `pytest`, roughly one file per area: the dossier sections (`test_section*.py`), login and
accounts (`test_auth.py`, `test_login_ui.py`, `test_admin.py`), document readers (`test_rule_*.py`,
`test_extraction_*.py`, `test_local_read.py`), eligibility, the agents and the committee (`test_teaching_agent.py`,
`test_service_agent.py`, `test_research_committee.py`, `test_committee.py`), the workflow and reviews, referees and
links, the assistant, the audit seal, storage, the privacy audit and the prompt-injection guard. They run on a temporary
SQLite database with a fake language model, so they need no keys and no internet. `fixtures/` holds the sample PDFs
the reader tests use.

### Other files

| File | Purpose |
| --- | --- |
| `pyproject.toml` | Project definition and libraries (add new libraries here). |
| `requirements.txt` | The one line Streamlit Cloud uses to install the project (`-e .`). |
| `alembic.ini` | Alembic settings. |
| `.streamlit/config.toml` | Theme colours and the 25 MB upload limit. Streamlit needs this exact folder name. |
| `.devcontainer/` | Development container for GitHub Codespaces. |
| `.gitignore` | Files that must never be committed (`.env`, `.venv`, caches, local data). |
| `.gitattributes` | Keeps line endings consistent between Windows and macOS. |
| `b-codespace-end` | Khadidja's first prototype of the agent graph, kept for reference. |

---

## Getting started

Prerequisite: Python 3.12 or later.

```bash
git clone https://github.com/k-amira-dev/Tarqiya.git
cd Tarqiya
python -m venv .venv
.venv\Scripts\python -m pip install -e .[dev]        # macOS/Linux: .venv/bin/python -m pip install -e .[dev]
```

Create a `.env` file in the project folder (see below), then start the app:

```bash
.venv\Scripts\python -m streamlit run app/Home.py
```

Open http://localhost:8501 and sign in.

---

## Configuration (.env)

The `.env` file is never committed. Ask the team lead for the values privately. The main settings:

| Setting | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection string (required). |
| `GROQ_API_KEY`, `GEMINI_API_KEY` | Language-model keys, needed only to run the agents. |
| `COMMITTEE_MODELS` | The models that form the committee. |
| `DOCUMENT_ENCRYPTION_KEY` | Key for the evidence files (AES-256-GCM). Without it the app refuses to store or read files. |
| `AUDIT_HMAC_KEY` | Key for the audit-log seals. |
| `EVIDENCE_DIR` | Folder where encrypted evidence files are stored. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `OUTREACH_FROM` | Mail server for referee emails. |
| `OUTREACH_REDIRECT_TO` | Test mode: send every referee email to this address instead. |
| `APP_BASE_URL` | Address used in email links (for example `http://localhost:8501`). |
| `OPENALEX_API_KEY` | OpenAlex access for the referee search. |
| `DEV_PASSWORD` | Password of the seeded test accounts. |

---

## Useful commands

```bash
.venv\Scripts\python -m tarqiya.db.seed                      # load policy data and test accounts
.venv\Scripts\python -m tarqiya.workflow.tools setup-db      # one time: LangGraph checkpoint tables
.venv\Scripts\python -m tarqiya.workflow.outreach send       # send queued referee emails
.venv\Scripts\python -m tarqiya.db.seal verify               # check the audit-log chain
.venv\Scripts\python -m tarqiya.admin create-user --email name@sharjah.ac.ae --name "Dr. Full Name" --college "College" --department "Department"
.venv\Scripts\python -m tarqiya.admin set-password --email name@sharjah.ac.ae
```

The seeded test accounts use a fictional `.test` email domain from the project's earlier working name. It is kept so
the existing accounts keep working.

---

## Tests

```bash
.venv\Scripts\python -m pytest
```

No database or keys are needed.

---

## Changing the database

1. Edit the models in `tarqiya/db/models/`.
2. `.venv\Scripts\python -m alembic revision --autogenerate -m "short description"`, and review the new file in
   `migrations/versions/`.
3. `.venv\Scripts\python -m alembic upgrade head`, and commit the model change and the migration together.

---

## Security notes

- Passwords are hashed with Argon2id; accounts lock after repeated failed logins.
- Evidence files are encrypted with AES-256-GCM; the key is kept outside the code and the database.
- The audit log is append-only and sealed with an HMAC-SHA256 chain, so edits, removals and insertions are detected.
- Language models receive evidence under short labels, never names; scans are read locally.
- Applicant text is treated as data: instruction-like text is detected and flagged, and a person confirms every score.
- Referee links are signed, expire, and need no login.

---

## Limitations

- Evaluated on 20 generated dossiers, not on real applications, and without real committee scores to compare with.
- The written scoring guidance for teaching and service items is an assumption until the promotion committee confirms it.
- Built on free tiers of hosted models, which limit requests and tokens.
- Two promotion tracks and one policy version. Administrator pages, single sign-on and university-system links are not built.
