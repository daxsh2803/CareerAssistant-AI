# CareerAssistant-AI — Technology stack

| Layer | Technology | Rationale / status |
|---|---|---|
| Frontend | React 18, TypeScript, Vite | Component-based workspace; TSX syntax verified, package build blocked |
| UI | Custom CSS tokens, Manrope/DM Sans, Lucide | Original restrained teal/ivory/blush visual system; fonts have system fallback |
| Maps | Leaflet + OpenStreetMap standard tiles | Real geographic display; no pins without supplied coordinates, network required |
| API | FastAPI / Uvicorn | Local REST and OpenAPI; TestClient integration tests executed |
| Validation | Pydantic v2 | Existing extraction schema plus job/API models |
| DB | SQLite / sqlite3 | Preserves original data model, parameterized SQL and additive migration |
| File parsing | PyMuPDF, python-docx | Real PDF/DOCX/TXT extraction, tested |
| Hosted LLM | Groq REST API via requests | Original `openai/gpt-oss-20b` default, configurable, bounded retry; live call unverified |
| Embeddings | Sentence Transformers / all-MiniLM-L6-v2 | Real local CPU model, configurable; not installed/executed here |
| Dense index | NumPy normalized vectors + manifest | Exact cosine at small corpus scale; persistent and version checked |
| Lexical | Custom BM25 | Actual term-frequency scoring; baseline verified |
| Fusion | Reciprocal Rank Fusion | Parent-job aggregation and deduplication; hybrid path unverified |
| Scoring | Deterministic Python | Transparent six-component weighted score; no LLM-decided percentage |
| Evaluation | Python / pytest | 20 tests passed, 10-candidate heuristic benchmark executed |
| Runtime config | python-dotenv / environment variables | Local secret and model configuration |

Recommended runtime: Python 3.11 and Node.js 22 LTS. Development container used Python 3.13.5 for tests, Node 22.16.0 for syntax transpilation. Full Python 3.11 install is not verified in this environment. SQLAlchemy/Alembic, FAISS/Chroma and third-party UI framework are not introduced: preserving the existing SQLite schema, exact search at small scale and a custom visual system reduce unnecessary dependencies. This is a checkpoint choice, not a claim that all preferred technologies are implemented.
