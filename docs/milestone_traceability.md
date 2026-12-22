# Milestone traceability — checkpoint 02

| Requirement | Implementation files | API/UI evidence | Test evidence | Status |
|---|---|---|---|---|
| M1.1 workflows, RAG concepts, multi-agent patterns, references | RESEARCH.md, technology_choices.md | Documentation | Review of source documents | Partially implemented; further source verification needed |
| M1.2 architecture and six agent definitions | ARCHITECTURE.md | Mermaid diagrams and agent table | Manual source inspection | Implemented; diagram rendering not verified |
| M1.3 profile create/retrieve/edit | database.py, backend/main.py | profiles API, profile editor | API tests | Backend verified; browser unverified |
| M1.3 upload and persistence/version review | resume_parser.py, backend/main.py | resume and active-resume API | PDF/DOCX/TXT, mocked provider upload and activation | Backend verified with mock; live unverified |
| M1.3 preferences/portfolio | backend/main.py, frontend | profile/portfolio APIs | portfolio and preference validation tests | Backend partly verified; UI unverified |
| M1.4 text parsing, file validation | resume_parser.py | Resume API | original parser tests | Implemented and verified |
| M1.4 live structured LLM extraction, review, retries | llm_extractor.py, backend/main.py | Groq upload/review | Pydantic test, mocked API test, missing-key test | Live blocked; richer schema incomplete |
| M1.4 five fictional resumes | data/sample_resumes | Resume fixtures | PDF text verification; not live LLM tested | Partially implemented |
| M2.1 job schema, cleaning, stable IDs, CSV/JSON quality report | backend/jobs.py, scripts/clean_jobs.py | jobs API and provenance badges | 180 fixture validation, exact deduplication | Implemented for synthetic fixture |
| M2.1 genuine curated real-company 150–200 roles | scripts/collect_jobs.py, scripts/import_historical.py | Historical import review queue | No external collection execution | Blocked; zero verified real postings |
| M2.1 database seed and metadata | backend/main.py, seed_database.py | jobs/map endpoints | API startup/fixture tests | Implemented and verified for fixture |
| M2.2 document preparation/chunking | backend/retrieval.py | retrieval chunk evidence | 540 prepared chunks counted | Implemented; section-based, not model-driven segmentation |
| M2.2 real embeddings / persistent vector index | backend/retrieval.py, build_index.py | semantic/hybrid search | Missing-index handling tested | Implemented but not verified; no index built |
| M2.2 BM25, filters, parent-job deduplication | backend/retrieval.py | search API | keyword search test | Keyword verified; filter coverage partial |
| M2.2 hybrid RRF and semantic retrieval | backend/retrieval.py | search mode | Not executed | Blocked on model/dependencies |
| M2.2 grounded generation | backend/explanation.py | opt-in narrative | Not live tested | Implemented but not verified |
| M2.3 shared saved candidate state/query/ranking/session | backend/main.py, backend/scoring.py | matching API, recommendations | profile matching, invalidation | Keyword path verified; semantic path blocked |
| M2.3 shared normalization, six weights, eligibility, gaps | backend/jobs.py, scoring.py | component evidence, tags | aliases, scoring consistency, explicit conflict | Core verified; degree/experience nuance incomplete |
| M2.3 numerical score deterministic / explanation fallback | backend/scoring.py | deterministic evidence | repeatability test | Verified core |
| M2.4 ten candidate profiles and independent relevance heuristic | evaluation/ | benchmark files | actual runs | Implemented synthetic heuristic; human annotation pending |
| M2.4 keyword/semantic/hybrid metrics | evaluation/benchmark.py | JSON reports | keyword results measured | Partial; semantic/hybrid blocked |
| M2.4 reranking evaluation | evaluation/evaluate_matching.py | JSON report | actual keyword reranking | Verified baseline, underperforms retrieval on heuristic labels |
| Swipe persistence / undo | backend/main.py, frontend | discovery endpoints and UI | API test | Backend verified; gestures unverified |
| Match meters | frontend/src/main.tsx | score ring, coverage, detail panel | TSX syntax only | UI unverified |
| Campus map | frontend Leaflet, map API | coordinates-only map | No real coordinates supplied | Partial; routing/radius unavailable |
| Timeline/calendar | backend/main.py, frontend | events and calendar | interview event sync | Partial; conflict/deadline feeds pending |
| Resume/portfolio drawer | frontend, backend | upload/download, links | mocked extraction and portfolio tests | Partial; preview/edit UI limitations |
| Kanban pipeline | backend/main.py, frontend | status persistence, history | duplicate save, status/event history | Backend verified; drag/drop unverified |
| Responsive premium UI | frontend/src | teal/ivory workspace | TSX syntax transpilation only | Implemented source; production build and visual verification blocked |
