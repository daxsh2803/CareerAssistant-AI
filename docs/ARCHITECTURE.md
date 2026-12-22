# CareerAssistant-AI — System architecture (checkpoint 02)

## Components and runtime boundaries

```mermaid
flowchart TD
  U[React + TypeScript workspace] --> A[FastAPI REST layer]
  S[Legacy Streamlit fallback] --> D[(SQLite candidate + resume + career state)]
  A --> D
  A --> P[PyMuPDF / python-docx parser]
  P --> G[Groq hosted LLM]
  G --> V[Pydantic validated review]
  V --> D
  A --> J[Job schema and cleaning]
  J --> K[Validated JSON + SQLite job records]
  K --> C[Section chunking]
  C --> E[MiniLM normalized embeddings]
  E --> I[(Persistent NumPy exact cosine index)]
  C --> B[BM25 lexical retrieval]
  I --> H[Parent job RRF]
  B --> H
  D --> M[Job-Resume Matching Agent]
  H --> M
  M --> X[Optional Groq explanation]
  M --> D
  A --> T[Swipe / saved / applications / calendar / portfolio]
  T --> D
```

Only the matching agent is implemented in this checkpoint. Semantic generation/index execution and live Groq calls are not verified. The separate legacy app should not write concurrently with the new backend because old writes lack version increments.

## Agent responsibilities

| Agent | Inputs | Responsibility / output | Dependencies | Status |
|---|---|---|---|---|
| Job-Resume Matching | Candidate ID, versioned skills, education, projects, interests; retrieved job chunks | Retrieve, compare, flag eligibility, compute scores, rank, persist evidence | SQLite, retrieval, scorer, optional Groq | Implemented; keyword path tested; semantic and live narrative unverified |
| Skill Gap | Candidate state + missing skills from matching | Prioritize gaps and learning resources | Matching results, future resource knowledge base | Future; basic gap tags from matching only |
| Resume | Candidate state + active resume + target role | Suggest factual resume revisions | Parser, candidate facts, matching evidence | Future |
| Cover Letter | Candidate facts + selected job | Draft truthful editable application letter | Candidate state, target job | Future |
| Interview | Candidate evidence + target role | Generate practice questions and feedback | Candidate state, job requirements | Future |
| Career Assistant | Candidate preferences + results from agents | Route requests, synthesize career action plan | Shared state, future agent orchestration | Future |

Future agents use the same candidate ID/version, should never invent candidate facts, and require user review before editing materials or submitting applications.

## Entity relationships

```mermaid
erDiagram
  CANDIDATES ||--o{ RESUMES : owns
  CANDIDATES ||--o{ SESSIONS : generates
  CANDIDATES ||--o{ SWIPES : performs
  CANDIDATES ||--o{ APPLICATIONS : tracks
  CANDIDATES ||--o{ EVENTS : schedules
  CANDIDATES ||--o{ PORTFOLIO : maintains
  APPLICATIONS ||--o{ HISTORY : records
  APPLICATIONS ||--o{ EVENTS : schedules
  JOBS ||--o{ APPLICATIONS : references_logically
  JOBS ||--o{ SWIPES : references_logically
```

Legacy candidate table stores personal fields plus JSON arrays (education, skills, experience, projects, certifications), preferences JSON, version and active resume ID. Resume metadata includes filename, type, size, path, upload timestamp, checksum, and validated extraction JSON. Candidate ID is unique, email unique. Applications use UNIQUE(candidate_id,job_id), history and event associations. Matching result JSON stores the complete evidence and source metadata; session records retain profile version and dataset fingerprint. Job IDs in application/swipe tables are logical references, not database foreign keys, so historical applications survive dataset replacement. Database initialization is additive SQLite migration logic, not Alembic. SQL statements use parameterized user values.

## Resume processing sequence

```mermaid
sequenceDiagram
  actor Student
  participant UI as React
  participant API as FastAPI
  participant LLM as Groq
  participant DB as SQLite and uploads
  Student->>UI: Select resume and consent
  UI->>API: Upload file
  API->>API: Validate size/type and parse text
  API->>LLM: Extract structured facts
  LLM-->>API: JSON response
  API->>API: Pydantic validation and skill normalization
  API->>DB: Save file and extraction metadata
  API-->>UI: Extracted profile for review
  Student->>UI: Correct and approve
  UI->>API: Activate reviewed version
  API->>DB: Update authoritative profile and increment version
```

On extraction failure the API reports an error and does not activate the resume. Existing personal data is not erased by empty extracted name/email. Scanned PDFs are rejected with a readable-text requirement rather than processed using OCR.

## Retrieval and matching data flow

```mermaid
flowchart LR
  Raw[Raw permitted records] --> Clean[Schema validation and dedupe]
  Clean --> Jobs[Processed postings]
  Jobs --> Docs[Section chunks with parent ID]
  Docs --> Dense[MiniLM vectors persisted]
  Docs --> Sparse[BM25]
  Profile[Saved candidate profile] --> Query[Candidate query]
  Query --> Dense
  Query --> Sparse
  Dense --> RRF[Parent job fusion]
  Sparse --> RRF
  RRF --> Compare[Evidence-based comparison]
  Profile --> Compare
  Compare --> Rank[Rank and eligibility flags]
  Rank --> Persist[Versioned sessions]
  Rank --> Explain[Optional grounded explanation]
```

The corpus fingerprint includes model identifier and document texts. It guards against loading a stale index. The retrieval service caches the in-process model/index and should be restarted after rebuilding data. Exact normalized cosine retrieval is separate from compatibility. The optional narrative receives selected evidence and retrieved chunks; user opts in, and failure leaves deterministic explanation and ranking intact.

## Security and migration

Local API binds to loopback. Restricted CORS allows localhost frontend only, but CORS is not authentication. Use only one local operator; don't deploy publicly. Files are randomized, size limited, and download paths checked. Groq key is read from local environment, not committed. The original DB path and uploads directory remain; migrate by copying backed-up files to the same relative path before startup. Data persistence and new versioning have tests; actual legacy-data migration with the user's private files is not performed here.
