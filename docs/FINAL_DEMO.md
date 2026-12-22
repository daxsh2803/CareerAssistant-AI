# Final demonstration — live checklist

Before demo: configure .env, run setup_windows.cmd, build_index.cmd, start_backend.cmd and start_frontend.cmd. Open http://127.0.0.1:5173. Use a sample resume from data/sample_resumes. Never show the API key. Practice listings are synthetic.

1. Profile: “I create a student profile, upload a resume and review the extracted skills, education and projects before activation.” Show upload and review.
2. Discovery: “The RAG pipeline retrieves internships using BM25, sentence embeddings and hybrid fusion.” Search in hybrid mode; if index is unavailable, show keyword mode and disclose fallback.
3. AI recommendations: “The matching agent ranks roles using documented skills, qualifications and project evidence.” Show a score and matched/missing skills.
4. Skill gap: select the same role; “The system identifies missing and partially demonstrated skills and gives targeted preparation steps.”
5. Application customization: consent, generate, review and edit resume/letter; “The LLM prioritizes existing profile records instead of inventing experience.” Attach reviewed materials to tracker.
6. Interview preparation: “The interview agent uses the job, profile and gaps to generate questions and revision topics.” Start a five-question mock interview, type an answer, submit it, and show the score breakdown, feedback and example answer. Advance to the next question. Demonstrate Save → Saved → Save on an opportunity card.
7. Career assistant: ask why the selected role fits and then “What should I learn first?” Show source IDs and follow-up context.
8. Tracker: “I originally introduced the application tracker in Milestone 2. In Milestone 4 I extended it with lifecycle stages, notes, deadlines, interview schedules, follow-ups and attached application materials.” Edit a practice record and show reminders/calendar and filters.
9. Evaluation: “The backend has 31 passing tests, including an integrated workflow with mocked LLM responses. Keyword retrieval P@5 was 1.0 over ten synthetic profiles; live semantic and provider validation need separate verification.” Show results and report. Do not claim live metrics unless actually run.

## Local acceptance checklist
- [ ] Frontend npm run build succeeds; no browser console errors.
- [ ] PDF upload extracts correct facts through live Groq; review before activation.
- [ ] Semantic and hybrid retrieval return relevant jobs; compare results with keyword.
- [ ] All four agents return grounded live output; check no unsupported candidate facts.
- [ ] Follow-up assistant question retains selected role and earlier message.
- [ ] Attach documents, navigate to tracker, edit dates/status; check calendar, refresh persistence and completed filters.
- [ ] Run evaluation commands and capture actual semantic/hybrid results.
- [ ] Record real response latency and token usage; compare models only if evaluated.
