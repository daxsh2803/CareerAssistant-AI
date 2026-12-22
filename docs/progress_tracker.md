# CareerAssistant-AI — checkpoint state

Checkpoint 02: original Milestone 1 preserved, additive backend and React/TypeScript migration authored, synthetic fixture and keyword benchmark executed. This is not the complete final project.

## Original audit

The 22-entry source ZIP contained Streamlit app, SQLite helper, parser, Groq REST extractor, three text fixtures, six tests, research/architecture/stack documents and original generator. No M2 modules, runtime database, uploaded resumes or React project. All six original tests passed before modifications. Legacy source remains; only extractor updated to configurable model/retries.

## Implementation choices

- FastAPI modular core, sqlite3 additive schema rather than ORM/Alembic; same `data/careerassistant.db` and `uploads/` paths.
- Custom CSS/React components and Leaflet; no Tailwind, shadcn, React Router or paid APIs. Simple state-based navigation.
- CPU MiniLM + NumPy exact index rather than Chroma/FAISS. BM25 + parent RRF. Index fingerprint guards stale corpus.
- Role-specific synthetic scenarios because runtime collection blocked; no real vacancies falsely presented.
- Six-weight deterministic scoring and optional grounded Groq narrative. Profile version and dataset signature invalidate stale results. Single local operator, no authentication.

## Actual execution

- `python -m pytest -q` → 20 passed. Original six plus fourteen new tests. One upload test mocks provider extraction; no live Groq test.
- `python -m scripts.clean_jobs` → 180 valid synthetic records; zero rejected/duplicates under rules.
- `python -m scripts.verify_project` → 180 jobs, 540 prepared chunks, no installed semantic model/index.
- `python -m evaluation.evaluate_retrieval` and matching equivalent → actual keyword metrics, semantic/hybrid not executed.
- TypeScript transpileModule on both TSX files → zero syntax diagnostics; not dependency-aware type checking.
- npm registry lookup → DNS failure EAI_AGAIN; package install/build and browser tests not executed.
- Historical source adapter implemented, not executed; actual real-data import and curation pending.

## Next acceptance gate (in order)

1. Run `setup_windows.cmd` on a laptop with network. Fix actual npm/pip errors if any; verify `npm run build`.
2. Configure Groq locally; exercise five fictional resume PDFs and review factual extraction.
3. Replace fixture with 150–200 permission-reviewed actual postings, with manually verified requirement/provenance fields.
4. Build semantic index, verify semantic and hybrid retrieval, curate new relevance labels, execute both evaluations.
5. Test browser workflows and improve UI gaps (onboarding, detailed filters, true map/radius/routing, calendar conflicts, portfolio/resume preview, mobile nav). Review security before any non-local deployment.
6. Only then declare full M1–M2 completion. Git publishing is user-controlled.
