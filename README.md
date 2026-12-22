# Milestone 4 update

Start with [Final project report](docs/FINAL_PROJECT_REPORT.md) and [Final demo / acceptance checklist](docs/FINAL_DEMO.md). Existing tracker extended; run `build_index.cmd` again. Run `python -m evaluation.milestone4_benchmark` for local keyword latency. 31 backend tests passed; live Groq, semantic/hybrid and frontend verification remain pending.

# CareerAssistant-AI — Integrated development checkpoint 02

CareerAssistant-AI is a local academic career-assistance workspace. This checkpoint extends the original working Streamlit milestone without removing it. The new workspace uses React + TypeScript and FastAPI; both share the legacy SQLite candidate and resume database. **This is a partial, not final academic submission.**

## Status at delivery

- Original Milestone 1 automated tests: 6 passed.
- Original baseline automated tests: 20 passed (including API tests and one mocked LLM provider integration).
- Dataset: 180 synthetic training scenarios, 30 role specializations, 6 assignment sectors; **zero verified real vacancies**. These are NOT available internships, and must not be submitted as a real-company corpus.
- Document preparation: 540 chunks generated in memory; zero embeddings indexed at delivery. The model and index must be downloaded/built locally.
- Semantic/hybrid retrieval code exists; it has not been executed successfully because model weights and Sentence Transformers are absent.
- Keyword and compatibility reranking benchmark executed on 10 fictional candidates, with heuristic labels. Refined reranking restores nDCG@10 to 0.958472 and P@10 to 0.84 on the same synthetic tuning benchmark; independent validation remains pending.
- React TSX syntax transpilation passed. npm registry DNS access failed in the build environment, so the production build and browser interaction tests are **unverified**.
- Live Groq extraction and optional Groq explanations are unverified without local credentials and network access.
- Map integration has no pinned roles until legitimately sourced coordinates are supplied. No commute calculations are claimed.

See [progress tracker](docs/progress_tracker.md), [traceability](docs/milestone_traceability.md), [architecture](docs/ARCHITECTURE.md), [technology stack](docs/TECH_STACK.md), and [evaluation report](evaluation/results/evaluation_report.md).

## Quick start — Windows + VS Code

1. Extract this ZIP into a NEW folder. Keep the original repository as a backup. Open the extracted `CareerAssistant-AI` folder in VS Code (the folder containing `README.md`). Use **Command Prompt** terminal.
2. Install Python 3.11 and Node.js 22 LTS (compatible Node 20 also suitable). Ensure the `py` launcher and `npm` commands work. Run:

```cmd
setup_windows.cmd
```

The script creates `.venv`, installs backend and frontend dependencies, attempts a full production build and runs tests. If it fails, use its actual error output to debug; do not proceed as though setup succeeded. Alternatively execute manually from the repository root:

```cmd
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-next.txt
copy .env.example .env
cd frontend
npm install
npm run build
cd ..
```

3. Open `.env` in VS Code and put your own Groq key after `GROQ_API_KEY=`. Leave the key on your laptop; never send it in chat or commit it. Change `GROQ_MODEL` only to a model supported by your Groq account. The original model ID is preserved as the default.
4. Build the genuine semantic vector index (internet required for first model download; CPU execution):

```cmd
build_index.cmd
```

Do not run it during every query. Rebuild after changing the cleaned dataset or model. If it fails, Settings → Keyword baseline permits clearly labelled non-semantic testing. This does NOT satisfy the semantic RAG milestone.
5. Open two VS Code Command Prompt terminals, both in the root folder. Terminal 1:

```cmd
start_backend.cmd
```

Terminal 2:

```cmd
start_frontend.cmd
```

Open http://127.0.0.1:5173 in your browser. API documentation: http://127.0.0.1:8000/docs. Use the website, not the Swagger UI, for normal interaction.
6. Create a fictional student, upload a sample PDF from `data/sample_resumes/`, review the structured extraction, activate the resume, edit preferences, then click Find my internships. See [demo workflow](docs/demo_workflow.md).

### Preserve existing local data

The uploaded original archive had no database or personal resumes. If your local original repository contains `data/careerassistant.db` and `uploads/`, stop both apps, back them up, then copy those files/directories to the same relative locations in the extracted checkpoint. Starting the backend adds columns and tables to the existing schema without deleting candidate/resume rows. New match sessions are versioned. Do not edit the same database with the legacy Streamlit app and the new backend simultaneously: legacy writes don't increment the new profile version. Older resumes without stored extraction must be uploaded again for review/activation.

### Legacy app fallback

The original `app.py`, database, parser and original setup file remain. To run original Milestone 1 independently: `.venv\Scripts\python.exe -m streamlit run app.py`. Do not execute `setup_careerassistant.py` on this checkpoint; it is retained only as original source and may overwrite files. Original Groq extraction now has configurable model and bounded retries.

## Architecture

```mermaid
flowchart LR
  UI[React + TypeScript] --> API[FastAPI]
  API --> DB[(SQLite shared candidate state)]
  API --> RES[Resume parser + review]
  RES --> G[Groq structured extraction]
  G --> RES
  RES --> DB
  API --> KB[Validated job dataset]
  KB --> R[Chunking + MiniLM vectors + BM25]
  R --> M[Deterministic matching agent]
  DB --> M
  M --> E[Optional grounded Groq narrative]
  M --> DB
  API --> TRACK[Swipe / Kanban / calendar / portfolio]
  TRACK --> DB
```

The exact cosine index uses persistent NumPy matrices rather than Chroma/FAISS. At this corpus size, brute-force normalized dot products are simple and inspectable. BM25 uses corpus term frequencies and document-length normalization; parent-job reciprocal rank fusion deduplicates chunks. Retrieval relevance and compatibility are separate outputs. The six component weights follow the specification; the score is not a hiring probability.

## Dataset provenance and real-data path

`data/raw/jobs_raw.json`, `data/processed/jobs_cleaned.json`, `data/processed/jobs_cleaned.csv`, and `data/reports/data_quality_report.json` are supplied. All 180 rows are generated from role-specific skills and six distinct assignment contexts. They contain no actual vacancy, salary, address, application link or deadline claims. This combinatorial dataset is a development fixture, not proof of real-world diversity or hiring quality.

`python -m scripts.demo_dataset` regenerates the fixture; `python -m scripts.clean_jobs` validates, normalizes, deduplicates and exports it. `python -m scripts.seed_database` initializes SQLite. For real data, review permissions and sources, curate required/preferred skills and requirements directly from each posting, and prepare JSON conforming to `backend/jobs.py::Job`. `python -m scripts.collect_jobs PATH_TO_REVIEWED_JSON` imports it. Clean and rebuild the index, then restart backend. The optional `scripts.import_historical` adapter can collect a historical review queue after an explicit license/terms acknowledgement; it has not been executed here and is not a verified job dataset. See `docs/data_provenance.md`.

## Testing / evaluation

From root with the virtual environment Python:

```cmd
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m scripts.verify_project
.venv\Scripts\python.exe -m evaluation.evaluate_retrieval
.venv\Scripts\python.exe -m evaluation.evaluate_matching
```

The included evaluation labels are heuristic role-based judgments over the synthetic fixture, not independently human-annotated hiring decisions. Recreate and review the ground truth for a replacement dataset before rerunning metrics.

## GitHub publishing

Use your existing repository's actual Git remote; no remote was provided or modified. Safest: create a branch in the existing Git clone, copy the checkpoint source into it while preserving `.git` and runtime data, inspect changes, then:

```cmd
git checkout -b careerassistant-integrated-checkpoint
git status
git add .
git diff --cached --stat
git commit -m "Add integrated CareerAssistant-AI development checkpoint"
git push -u origin careerassistant-integrated-checkpoint
```

Before committing, inspect staged files for `.env`, local databases, real resumes, caches, and unauthorized third-party job descriptions. Do not publish private or permission-unreviewed material. No GitHub push was performed here.

## Limitations / next acceptance gate

Local single-user application, no authentication or encryption-at-rest. Do not expose its API to the network. Structured editor uses original extraction schema; richer resume fields and evidence-aware experience interpretation remain limited. Synthetic corpus and heuristic labels do not satisfy real-job evaluation. Browser build, real embedding index, live Groq calls, and actual map/routing all require verification. Remaining UI enhancements include full onboarding wizard, richer filters, mobile bottom nav, map radius/commute, calendar conflict detection, portfolio editing and resume previews. Future five agents are documented only, not simulated as working. Full production hardening and multi-user access are out of scope for this checkpoint.

## Milestone 3
See [Career Studio setup and limitations](docs/MILESTONE3.md).

### Refined M4
Save/Saved now toggles persistent bookmarks. Removing a bookmark does not erase a progressed application or attached materials. Interview Preparation includes a five-question graded mock session with persisted answers, model answers, rubric feedback and final average. Refresh matches to use the new ranking policy.
