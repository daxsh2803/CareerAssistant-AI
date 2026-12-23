# 01 — Architecture, Tech Stack & Database Schema

> **CareerAssistant-AI** (local academic career-assistance workspace)  
> Generated from direct inspection of `backend/`, `frontend/src/`, `database.py`, `resume_parser.py`, `llm_extractor.py`, `scripts/build_index.py`, `requirements.txt`, `requirements-next.txt`, and `frontend/package.json`.

---

## 1. High-Level Project Overview

**CareerAssistant-AI** solves the fragmented internship preparation workflow for students by unifying candidate profiling, resume parsing, hybrid RAG job retrieval, deterministic compatibility scoring, skill-gap diagnostics, evidence-grounded application tailoring, rubric-graded mock interviews, and application/calendar tracking inside a single local-first workspace.

Instead of relying on an opaque LLM to rank jobs or rewrite resumes with hallucinated claims, CareerAssistant-AI separates concerns strictly:

- **Deterministic Core:** Schema validation (`backend/jobs.py`), BM25 + MiniLM hybrid retrieval (`backend/retrieval.py`), 6-component weighted match scoring (`backend/scoring.py`), and rule-based gap analysis (`backend/milestone3.py::gap_analysis`).
- **Bounded, Opt-In AI:** Groq-hosted LLM calls are used *only* for structured resume extraction (`llm_extractor.py`), optional match narratives (`backend/explanation.py`), index-based resume reordering + bullet suggestions (`backend/milestone3.py::materials`), interview plan generation & rubric grading (`backend/interview_practice.py`), and conversational comparison (`backend/main.py::m3_assistant`). Every M3/M4 AI endpoint requires an explicit `consent: true` flag.
- **Legacy Fallback:** The original Milestone 1 Streamlit app (`app.py`) remains alongside the React + FastAPI workspace and shares the SQLite database file (`data/careerassistant.db`), though both must not write concurrently because legacy writes do not increment `candidates.version`.

### How the 13 Core Modules Connect

| # | Sidebar Module | Frontend Component / View | Primary Backend Endpoints | Shared State / Data Dependencies |
|---|---|---|---|---|
| 1 | **Overview** | `main.tsx` (`page === 'Overview'`) | `GET /api/dashboard/{cid}` | Profile completion, latest valid `sessions` matches, `applications`, `events` |
| 2 | **My Profile** | `main.tsx` + `ProfileEditor.tsx` | `GET /api/profiles/{cid}`, `PATCH /api/profiles/{cid}` | Updates `candidates`, increments `version` (invalidating stale match sessions) |
| 3 | **Resume & Portfolio** | `main.tsx` + `ProfileEditor.tsx` | `POST /api/profiles/{cid}/resume`, `GET /api/profiles/{cid}/resumes`, `GET /api/profiles/{cid}/resumes/{rid}/download`, `POST /api/profiles/{cid}/active-resume`, `/api/portfolio*` | Stores raw file in `uploads/`, parsed JSON in `resumes.extraction`, sets `candidates.active_resume` and increments `version` |
| 4 | **Discover Internships** | `main.tsx` (Grid / List / Swipe) | `GET /api/jobs`, `POST /api/search`, `POST /api/discovery/swipe`, `POST /api/discovery/{cid}/undo`, `GET /api/discovery/{cid}` | Searches `Retriever` (`hybrid` / `semantic` / `keyword`); swipes persist to `swipes` and auto-save bookmarks |
| 5 | **AI Recommendations** | `main.tsx` | `POST /api/matching`, `GET /api/matching/{sid}` | Runs hybrid retrieval + `compare()` + `rank_matches()` + optional Groq `enrich()`; persists versioned `sessions` |
| 6 | **Saved Opportunities** | `main.tsx` | `POST /api/saved`, `GET /api/saved/{cid}`, `DELETE /api/saved/{aid}` | Toggles `applications.bookmarked` without deleting progressed records, notes, dates, or attached materials |
| 7 | **Application Tracker** | `Tracker.tsx` (11-stage Kanban) | `GET /api/applications/{cid}`, `PATCH /api/applications/{aid}`, `GET /api/applications/{aid}/history` | Tracks status lifecycle, `history`, dates, notes, and attached tailored materials; syncs dates into `events` |
| 8 | **Deadlines & Calendar** | `main.tsx` | `GET /api/calendar/{cid}`, `POST /api/calendar/events`, `PATCH /api/calendar/events/{eid}`, `DELETE /api/calendar/events/{eid}` | Displays manual reminders + auto-synced `deadline`, `interview_date`, and `follow_up` events from `applications` |
| 9 | **Skill Gap Analysis** | `CareerStudio.tsx` (`tab === 'gaps'`) | `POST /api/m3/gaps` | Deterministic gap audit comparing `candidates` skills/projects/education/experience vs. target `job` |
| 10 | **Application Customization** | `CareerStudio.tsx` (`tab === 'materials'`) | `POST /api/m3/materials`, `POST /api/m4/materials` | LLM returns integer reorder indices only; server renders factual resume/cover letter and saves to `applications.tailored_resume` / `cover_letter` |
| 11 | **Interview Preparation** | `CareerStudio.tsx` (`tab === 'interview'`) + `InterviewPractice.tsx` | `POST /api/m3/interview`, `POST /api/m4/interview/start`, `POST /api/m4/interview/answer`, `GET /api/m4/interview/{cid}/{jid}` | Persists 5-question rubric-graded sessions in `interview_practice`, bound to `candidates.version` |
| 12 | **Career Assistant** | `CareerStudio.tsx` (`tab === 'assistant'`) | `POST /api/m3/assistant` | Multi-turn RAG chat (`career_chat` table) injecting up to 6 retrieved jobs + up to 5 selected `compareIds` + optional delegated agent output |
| 13 | **Settings** | `main.tsx` | `POST /api/profiles` | Controls client-side `mode` (`hybrid` / `semantic` / `keyword`), `aiExplain`, theme (`light` / `dark`), and multi-candidate creation |

---

## 2. Mermaid Diagrams

### 2.1 Full System Architecture

```mermaid
flowchart TB
  subgraph Client["Frontend — React 18 + TypeScript + Vite (127.0.0.1:5173)"]
    UI["main.tsx (App shell & 13 views)"]
    PE["ProfileEditor.tsx"]
    CS["CareerStudio.tsx"]
    IP["InterviewPractice.tsx"]
    TR["Tracker.tsx"]
    LS["localStorage (active candidate id)"]
    UI --> PE
    UI --> CS
    CS --> IP
    UI --> TR
    UI --> LS
  end

  subgraph Legacy["Legacy Fallback (Optional)"]
    ST["app.py (Streamlit M1)"]
  end

  subgraph API["Backend — FastAPI + Uvicorn (127.0.0.1:8000)"]
    MAIN["backend/main.py (REST routes & migrations)"]
    RP["resume_parser.py (PyMuPDF / python-docx)"]
    LE["llm_extractor.py (Pydantic extraction)"]
    JOBS["backend/jobs.py (Job schema & aliases)"]
    RET["backend/retrieval.py (Retriever)"]
    SCORE["backend/scoring.py (compare & rank_matches)"]
    EXP["backend/explanation.py (enrich)"]
    M3["backend/milestone3.py (gaps, materials, llm)"]
    PRAC["backend/interview_practice.py (5-Q rubric)"]

    MAIN --> RP
    MAIN --> LE
    MAIN --> JOBS
    MAIN --> RET
    MAIN --> SCORE
    MAIN --> EXP
    MAIN --> M3
    MAIN --> PRAC
  end

  subgraph Storage["Local Persistence"]
    DB[("SQLite (data/careerassistant.db)")]
    UP["uploads/ (raw PDF/DOCX/TXT)"]
    DATA["data/processed/jobs_cleaned.json"]
    IDX[("NumPy Index (storage/vector_index/)")]
  end

  subgraph External["External API (Opt-in w/ consent)"]
    GROQ["Groq Chat Completions API"]
  end

  UI -->|"JSON / FormData REST (CORS localhost:5173)"| MAIN
  ST -->|"Shared DB (do not write concurrently)"| DB
  MAIN --> DB
  RP --> UP
  JOBS --> DATA
  RET --> IDX
  RET --> DATA
  LE --> GROQ
  EXP --> GROQ
  M3 --> GROQ
  PRAC --> GROQ
```

### 2.2 Hybrid RAG & 6-Component Deterministic Scoring Pipeline

```mermaid
flowchart LR
  A["Candidate Profile or Search Query"] --> B["Query Construction (skills + edu + projects + exp + domains)"]
  B --> C["Filter Pass (domain, work_mode substring match)"]

  subgraph Indexing["Offline Index Build (scripts/build_index.py)"]
    J["jobs_cleaned.json (180 synthetic scenarios)"] --> CH["Section Chunking (140-word stride, 160-word window = 540 chunks)"]
    CH --> EMB["all-MiniLM-L6-v2 Normalized Float32 Embeddings"]
    EMB --> NPY[("vectors.npy + manifest.json (SHA-256 signature)")]
  end

  C --> D["BM25 Lexical Score (k1=1.5, b=0.75)"]
  C --> E["Dense Cosine Dot Product (vectors @ query_vec)"]
  NPY --> E

  D --> PD["Parent-Job Dedup (best positive chunk per job_id)"]
  E --> PE["Parent-Job Dedup (best dense chunk per job_id)"]

  PD --> RRF["Reciprocal Rank Fusion: sum(1 / (60 + rank))"]
  PE --> RRF

  RRF --> TOP["Top K Candidates (limit=60 for matching)"]
  TOP --> CMP["scoring.py::compare(profile, job)"]

  subgraph Scorer["6-Component Weighted Fit Score"]
    S1["required skills: 40%"]
    S2["preferred skills: 10%"]
    S3["education eligibility: 15%"]
    S4["experience months: 15%"]
    S5["project skill overlap: 15%"]
    S6["domain interest: 5%"]
  end

  CMP --> Scorer
  Scorer --> ELIG["Eligibility Guard (conflict/review caps score at 49)"]
  ELIG --> RNK["rank_matches(): 90/(1 + i/10) + 0.1 * score"]
  RNK --> OPT{"explain_with_llm?"}
  OPT -->|"Yes (top 5 only)"| NARR["explanation.py::enrich() via Groq"]
  OPT -->|"No"| OUT["Persist versioned session in SQLite"]
  NARR --> OUT
```

### 2.3 End-to-End User Journey Flowchart

```mermaid
flowchart TD
  START(["Create Student Profile (POST /api/profiles)"]) --> RES["Upload Resume PDF/DOCX/TXT (POST /api/profiles/{cid}/resume)"]
  RES --> PARSE["Extract Text (PyMuPDF / python-docx) -> Groq JSON Extraction"]
  PARSE --> REV["Review & Edit Extracted Profile (ProfileEditor.tsx)"]
  REV --> ACT["Confirm & Activate Resume (POST /api/profiles/{cid}/active-resume)"]
  ACT --> VER["candidates.version += 1 (stale sessions invalidated)"]

  VER --> MATCH["Find My Internships (POST /api/matching)"]
  MATCH --> REC["AI Recommendations (Ranked cards + compatibility rings)"]
  REC --> DISC["Discover / Swipe Cards (POST /api/discovery/swipe)"]
  REC --> SAVE["Bookmark / Save (POST /api/saved)"]

  REC --> GAP["Skill Gap Analysis (POST /api/m3/gaps)"]
  SAVE --> GAP
  GAP --> MAT["Generate Tailored Materials (POST /api/m3/materials)"]
  MAT --> ATT["Attach Resume & Cover Letter to Tracker (POST /api/m4/materials)"]

  ATT --> INT["Interview Preparation (POST /api/m3/interview + 5-Q Mock)"]
  INT --> GRADE["Submit Answers -> 100-pt Rubric Grading (POST /api/m4/interview/answer)"]

  ATT --> TRK["Application Tracker Kanban (PATCH /api/applications/{aid})"]
  GRADE --> TRK
  TRK --> CAL["Auto-Synced Deadlines, Interviews & Follow-ups (events table)"]
  REC --> ASST["Career Assistant RAG Chat & Role Comparison (POST /api/m3/assistant)"]
```

---

## 3. Complete Tech Stack Breakdown

### 3.1 Backend Dependencies (`requirements-next.txt` & `requirements.txt`)

| Library | Constraint | Exact Role in Codebase | Why Chosen Over Alternatives |
|---|---|---|---|
| `fastapi` | `>=0.115,<1` | REST API framework, Pydantic request/response validation, lifespan hooks, CORS (`backend/main.py`) | Faster, typed, auto-generates OpenAPI docs (`/docs`), and async-friendly compared to Flask/Django for a stateless JSON + file-upload API. |
| `uvicorn` | `>=0.30,<1` | ASGI server launching `backend.main:app` on `127.0.0.1:8000` (`start_backend.cmd`) | Standard lightweight ASGI runner for FastAPI in local Windows development. |
| `python-multipart` | `>=0.0.18,<1` | Enables FastAPI `UploadFile` / `File(...)` parsing for resume uploads | Required dependency for `multipart/form-data` endpoints in FastAPI. |
| `python-dotenv` | `>=1,<2` | Loads `GROQ_API_KEY`, `GROQ_MODEL`, and `EMBEDDING_MODEL` from `.env` (`backend/main.py:1-2`) | Keeps API secrets out of source code with zero external config service. |
| `numpy` | `>=1.26,<3` | Stores float32 normalized vectors (`storage/vector_index/vectors.npy`) and runs exact cosine similarity via matrix-vector dot product (`self.vectors[ids] @ vec`) | At 180 jobs / 540 chunks, exact brute-force NumPy dot products are sub-millisecond, dependency-light, and inspectable—no Chroma, Qdrant, or FAISS C++ build overhead. |
| `sentence-transformers` | `>=3,<6` | Loads `all-MiniLM-L6-v2` on CPU to encode job chunks offline (`Retriever.build`) and queries online (`Retriever.search`) | Strong local semantic retrieval quality on CPU without paying per-token embedding API costs or leaking search queries. |
| `httpx` | `>=0.27,<1` | Installed for async/test HTTP client compatibility (e.g., FastAPI `TestClient` in `tests/`) | Required by Starlette/FastAPI `TestClient` for automated API tests. |
| `streamlit` | `>=1.35,<2` | Powers legacy Milestone 1 UI (`app.py`) | Kept for backward compatibility and milestone traceability without affecting the React + FastAPI runtime. |
| `pymupdf` | `>=1.24,<2` | Extracts readable text from uploaded PDFs in memory (`resume_parser.py:22-23`) | Significantly faster and cleaner layout text extraction than `PyPDF2` with simple stream support (`pymupdf.open(stream=content)`). |
| `python-docx` | `>=1.1,<2` | Extracts paragraphs **and** table cell text from `.docx` resumes (`resume_parser.py:24-29`) | Native OOXML handling preserves structured tables commonly used in student resumes. |
| `pydantic` | `>=2,<3` | Validates request bodies, `CandidateExtraction`, `Job` dataset rows, and `Narratives` LLM outputs | Enforces strict types, URL safety, alias normalization, and `extra='ignore'` against LLM JSON drift. |
| `requests` | `>=2.31,<3` | Calls Groq OpenAI-compatible Chat Completions endpoint (`llm_extractor.py`, `backend/explanation.py`, `backend/milestone3.py`) | Simple synchronous HTTP client with explicit `(connect, read)` timeouts and status checks. |
| `pytest` | `>=8,<10` | Runs the 31-test backend regression suite (`tests/`) | Clean fixtures (`tmp_path`, `monkeypatch`) for isolated SQLite testing without external dependencies. |
| `sqlite3` *(stdlib)* | Python stdlib | Local relational persistence (`database.py`, `backend/main.py`) | Zero-setup single-file database; ideal for a local single-user academic prototype without Docker/Postgres. |

### 3.2 Frontend Dependencies (`frontend/package.json`)

| Library | Version | Exact Role in Codebase | Why Chosen Over Alternatives |
|---|---|---|---|
| `react` / `react-dom` | `^18.3.1` | Component rendering, hooks state management (`main.tsx`, `CareerStudio.tsx`, `InterviewPractice.tsx`, `Tracker.tsx`, `ProfileEditor.tsx`) | Mature ecosystem, fast local builds, straightforward state flow without Redux overhead. |
| `typescript` | `^5.7.2` | Compile-time type checking (`tsc --noEmit` in `npm run build`) | Catches prop/API shape errors early across the 5 TSX modules. |
| `vite` | `^6.0.0` | Dev server (`127.0.0.1:5173`) and production bundler (`vite build`) | Instant HMR and minimal configuration compared to Webpack/CRA. |
| `lucide-react` | `^0.468.0` | Crisp SVG icons for navigation, cards, actions, and theme toggle | Tree-shakeable, uniform stroke weight, zero external icon font dependency. |
| `react-markdown` | `^10.1.0` | Safely renders Groq Markdown responses in `CareerStudio.tsx` (`MarkdownResponse`) | Avoids `dangerouslySetInnerHTML` XSS risks while allowing custom styled React components. |
| `remark-gfm` | `^4.0.1` | Extends `react-markdown` with GitHub Flavored Markdown (tables, strikethrough, task lists) | Enables clean comparison tables and checklists generated by the Career Assistant. |
| `leaflet` / `@types/leaflet` | `^1.9.4` / `^1.9.15` | Imported in `main.tsx` (`import L from 'leaflet'`) for future coordinate-pinned internship map support | Lightweight open-source mapping library (no Google Maps API key required). Currently unused visually until verified lat/lon coordinates exist. |

---

## 4. Database Schema (`database.py` + `backend/main.py` Migrations)

The database lives at `data/careerassistant.db` (defined in `database.py:5`). Foreign keys are enabled on every connection (`PRAGMA foreign_keys=ON`, `database.py:11`). Schema creation uses **additive SQLite migrations** in `backend/main.py:19-40` (checking `PRAGMA table_info(...)` before issuing `ALTER TABLE`).

### 4.1 Core Legacy Tables (`database.py:14-28`)

| Table | Columns & Types | Constraints / Notes |
|---|---|---|
| **`candidates`** | `id` (`INTEGER PK AUTOINCREMENT`), `full_name` (`TEXT NOT NULL`), `email` (`TEXT NOT NULL UNIQUE`), `phone` (`TEXT`), `location` (`TEXT`), `summary` (`TEXT`), `skills` (`TEXT` JSON array), `education` (`TEXT` JSON array), `experience` (`TEXT` JSON array), `projects` (`TEXT` JSON array), `certifications` (`TEXT` JSON array), `created_at` (`TEXT DEFAULT CURRENT_TIMESTAMP`) | Extended by `backend/main.py:22-23` with: **`preferences`** (`TEXT DEFAULT '{}'`), **`version`** (`INTEGER DEFAULT 1`), **`active_resume`** (`INTEGER`). |
| **`resumes`** | `id` (`INTEGER PK AUTOINCREMENT`), `candidate_id` (`INTEGER NOT NULL REFERENCES candidates(id)`), `filename` (`TEXT NOT NULL`), `file_type` (`TEXT NOT NULL`), `file_size` (`INTEGER NOT NULL`), `stored_path` (`TEXT NOT NULL`), `uploaded_at` (`TEXT DEFAULT CURRENT_TIMESTAMP`) | Extended by `backend/main.py:24-25` with: **`checksum`** (`TEXT` SHA-256 hex digest), **`extraction`** (`TEXT` JSON `CandidateExtraction`). |

### 4.2 Extended Workspace Tables (`backend/main.py:26-40`, `358`)

| Table | Columns & Types | Constraints / Purpose |
|---|---|---|
| **`jobs`** | `id` (`TEXT PK`), `payload` (`TEXT NOT NULL` JSON `Job`) | Refreshed on every FastAPI startup (`DELETE FROM jobs` + bulk `INSERT` from `load_jobs()`). |
| **`sessions`** | `id` (`TEXT PK` UUID hex), `candidate_id` (`INTEGER REFERENCES candidates(id)`), `version` (`INTEGER`), `dataset` (`TEXT` retriever signature), `result` (`TEXT` JSON array of ranked matches), `created` (`TEXT DEFAULT CURRENT_TIMESTAMP`) | Versioned match snapshot. Marked `stale` if `candidates.version` or `Retriever.signature` changes. |
| **`applications`** | `id` (`INTEGER PK AUTOINCREMENT`), `candidate_id` (`INTEGER REFERENCES candidates(id)`), `job_id` (`TEXT`), `status` (`TEXT`), `notes` (`TEXT`), `resume_id` (`INTEGER`), `updated` (`TEXT DEFAULT CURRENT_TIMESTAMP`), `application_date`, `deadline`, `interview_date`, `interview_outcome`, `follow_up`, `follow_up_notes`, `tailored_resume`, `cover_letter` (`TEXT DEFAULT ''`), `bookmarked` (`INTEGER NOT NULL DEFAULT 1`) | `UNIQUE(candidate_id, job_id)`. Indexed on `(candidate_id, status)`. `job_id` is a *logical* reference (not FK) so historical applications survive dataset replacement. |
| **`history`** | `id` (`INTEGER PK AUTOINCREMENT`), `application_id` (`INTEGER REFERENCES applications(id) ON DELETE CASCADE`), `status` (`TEXT`), `created` (`TEXT DEFAULT CURRENT_TIMESTAMP`) | Audit log of every status transition for an application. |
| **`swipes`** | `id` (`INTEGER PK AUTOINCREMENT`), `candidate_id` (`INTEGER REFERENCES candidates(id)`), `job_id` (`TEXT`), `action` (`TEXT`: `'save'` / `'skip'`), `created_application` (`INTEGER`), `created` (`TEXT DEFAULT CURRENT_TIMESTAMP`) | Tracks discovery swipe decisions so `POST /api/discovery/{cid}/undo` can cleanly revert the last swipe. |
| **`events`** | `id` (`INTEGER PK AUTOINCREMENT`), `candidate_id` (`INTEGER REFERENCES candidates(id)`), `title` (`TEXT`), `start` (`TEXT` ISO date/datetime), `end` (`TEXT`), `kind` (`TEXT`), `application_id` (`INTEGER REFERENCES applications(id) ON DELETE SET NULL`) | Holds manual reminders and auto-synced `Application deadline`, `Interview`, and `Follow-up` entries. |
| **`portfolio`** | `id` (`INTEGER PK AUTOINCREMENT`), `candidate_id` (`INTEGER REFERENCES candidates(id)`), `title` (`TEXT`), `url` (`TEXT`), `description` (`TEXT`) | External GitHub/project links attached to a student profile. |
| **`interview_practice`** | `id` (`TEXT PK` UUID hex), `candidate_id` (`INTEGER NOT NULL REFERENCES candidates(id)`), `job_id` (`TEXT NOT NULL`), `profile_version` (`INTEGER NOT NULL`), `questions` (`TEXT NOT NULL` JSON), `answers` (`TEXT NOT NULL` JSON) | Persists 5-question mock sessions and graded rubric responses; locked to `profile_version`. |
| **`career_chat`** | `id` (`INTEGER PK AUTOINCREMENT`), `candidate_id` (`INTEGER`), `conversation_id` (`TEXT`), `role` (`TEXT`), `content` (`TEXT`) | Created lazily on first `POST /api/m3/assistant` call (`main.py:358`); stores multi-turn context (last 12 messages loaded per turn). |

### 4.3 Entity-Relationship Diagram

```mermaid
erDiagram
  CANDIDATES ||--o{ RESUMES : "owns"
  CANDIDATES ||--o{ SESSIONS : "generates"
  CANDIDATES ||--o{ SWIPES : "performs"
  CANDIDATES ||--o{ APPLICATIONS : "tracks"
  CANDIDATES ||--o{ EVENTS : "schedules"
  CANDIDATES ||--o{ PORTFOLIO : "maintains"
  CANDIDATES ||--o{ INTERVIEW_PRACTICE : "attempts"
  CANDIDATES ||--o{ CAREER_CHAT : "chats"
  APPLICATIONS ||--o{ HISTORY : "logs"
  APPLICATIONS ||--o{ EVENTS : "syncs"
  JOBS ||--o{ APPLICATIONS : "logical ref"
  JOBS ||--o{ SWIPES : "logical ref"
  JOBS ||--o{ INTERVIEW_PRACTICE : "logical ref"
```
