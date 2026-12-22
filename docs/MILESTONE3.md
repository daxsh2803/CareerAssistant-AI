# Milestone 3 — Career Studio

The original FastAPI / React application is extended, not replaced. Launch the React application, not legacy Streamlit app.py.

## Workflow
1. Run setup_windows.cmd, set GROQ_API_KEY in the generated .env locally, then run build_index.cmd.
2. Start start_backend.cmd and start_frontend.cmd in separate terminals. Open http://127.0.0.1:5173.
3. Create or select a candidate; upload and review a resume, or fill the profile manually.
4. Open an opportunity and choose Prepare for this role, or use AI Career Studio navigation.
5. Analyze gaps, generate application materials, create an interview plan or practice mock answers. Use the career assistant for retrieval-based guidance, comparison and explicit agent tasks.

## Implementation and limitations
- Skill gaps: explicit required/preferred skills and project technology evidence; degree, experience and qualification review. Soft skills and tools are represented in the existing skills field. Free-text qualifications, certifications, experience descriptions and responsibilities are exposed for review, not automatically verified. Missing profile evidence is not proof of missing capability. Existing matching score is unchanged.
- Application materials: Groq ranks original records and suggests bullet/keyword edits; deterministic resume and letter rendering uses original facts rather than free-generated factual assertions. Both drafts are editable and downloadable as TXT. Suggestions need student review. This is not a direct PDF/DOCX generator.
- Interview: Groq produces role-specific questions and preparation guidance from profile, role and gaps; mock practice passes previous output and student answer for feedback.
- Assistant: hybrid retrieval with explicit keyword fallback, role matching and gaps; selected agent task can invoke actual customization/interview/gap output. Selected roles can be compared. SQLite stores recent conversation turns per candidate and conversation ID; frontend conversation is session-scoped and does not restore past threads after navigating away. No external job search or application submission.
- Privacy: explicit consent required before AI requests. No API keys packaged. AI output remains draft; profile/job data is sent to Groq when consented. All 180 original jobs are synthetic practice scenarios.
- Validation: original and new Python tests pass; live Groq and frontend build require local dependencies/network and have not been validated in this environment. Semantic vectors and database are not bundled; rebuild index and recreate/import profile.
