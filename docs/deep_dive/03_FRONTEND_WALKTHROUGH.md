# 03 — Complete Frontend Walkthrough

Every source file inside `frontend/src/` (plus `frontend/index.html`) is documented below with component hierarchy, state flow, exact line ranges, and a complete action-to-API mapping.

---

## 1. Component Hierarchy & State Flow

```mermaid
flowchart TD
  HTML["frontend/index.html (#root)"] --> APP["main.tsx :: App() (root state owner)"]
  APP --> RING["Ring (match % conic-gradient)"]
  APP --> TAGS["Tags (skill / missing chips)"]
  APP --> CARD["JobCard (role card + bookmark toggle)"]
  APP --> PE["ProfileEditor.tsx (My Profile & Resume Review)"]
  APP --> CS["CareerStudio.tsx (Skill Gaps, Materials, Interview, Assistant)"]
  CS --> MD["MarkdownResponse (react-markdown + remark-gfm)"]
  CS --> IP["InterviewPractice.tsx (5-Q rubric mock interview)"]
  APP --> TR["Tracker.tsx (11-stage Kanban board)"]
```

**State Ownership Model:** There is no Redux, Zustand, or React Router. `App()` in `frontend/src/main.tsx` owns all shared workspace state (`page`, `cid`, `p`, `dash`, `jobs`, `matches`, `apps`, `events`, `resumes`, `portfolio`, `swipes`, `mode`, `aiExplain`, `dark`, `studioJob`), passes a single `api()` fetch helper down as a prop to child modules, and synchronizes state with SQLite via `refresh(id)` (`Promise.all` over 7 endpoints). Active candidate selection persists in `localStorage` under `'careerassistant-candidate'`.

---

## 2. `frontend/index.html` (Line 1)

- Sets viewport meta, `theme-color: #176b65`, `<title>CareerAssistant-AI — Your next chapter</title>`, favicon `/favicon.svg`, `#root` mount point, and Vite module script `/src/main.tsx`.

---

## 3. `frontend/src/main.tsx` (Lines 1–45)

**Purpose:** Entrypoint, API helper, navigation shell, and inline views for 9 of the 13 modules (Overview, My Profile, Resume & Portfolio, Discover Internships, AI Recommendations, Saved Opportunities, Deadlines & Calendar, Settings, plus slide-over detail & portfolio drawers).

### Block-by-Block Walkthrough
- **Lines 1–8 (Imports & API Base):** Imports React hooks, `lucide-react` icons, `ProfileEditor`, `CareerStudio`, `Tracker`, `leaflet` (`L`), and `./style.css`. Hardcodes `const BASE = 'http://127.0.0.1:8000'`.
- **Line 10 (`api(path, method, body)`):** Centralized `fetch` wrapper. Automatically omits `Content-Type` header when `body instanceof FormData` (letting the browser set multipart boundaries for resume uploads), parses JSON, and throws `Error(v.detail)` on non-OK HTTP responses.
- **Lines 11–12 (Navigation & Status Constants):**
  - `nav`: 5 grouped sidebar sections containing all 13 module labels and icons.
  - `statuses`: Ordered 11-stage pipeline (`Saved` → `Planning to apply` → `Applied` → `Application under review` → `Shortlisted` → `Assessment` → `Interview` → `Interview completed` → `Offer` → `Rejected` → `Withdrawn`).
- **Lines 13–16 (Shared Presentational Helpers):**
  - `parseDraft(s)`: Safe `JSON.parse` wrapper returning `{}` on invalid JSON.
  - `Ring({value})`: CSS `conic-gradient(var(--teal) ${value}%, var(--line) 0)` circular match gauge.
  - `Tags({values, missing})`: Renders teal skill chips or blush missing-skill chips.
  - `JobCard`: Renders company initials mark, title, `Ring`, location/work mode, synthetic provenance badge, truncated description (`slice(0, 165)`), top 5 required skills, mini progress bar (`matched_required / required_skills`), **View details**, and stateful **Save / Saved** toggle (`aria-pressed`).
- **Lines 17–22 (`App` State & Bootstrap):**
  - Declares all React state hooks (`page`, `profiles`, `cid`, `p`, `dash`, `jobs`, `matches`, `apps`, `events`, `resumes`, `portfolio`, `swipes`, `error`, `busy`, `notice`, `query`, `mode`, `view`, `domain`, `work`, `results`, `detail`, `drawer`, `review`, `draft`, `name`, `email`, `dark`, `mobile`, `month`, `aiExplain`, `studioJob`).
  - `run(label, fn)` (Line 19): Wraps async actions with loading spinner text (`busy`), error clearing, and error capture.
  - `refresh(id)` (Line 20): Fetches 7 endpoints in parallel via `Promise.all` (`/profiles/{id}`, `/dashboard/{id}`, `/applications/{id}`, `/calendar/{id}`, `/profiles/{id}/resumes`, `/portfolio/{id}`, `/discovery/{id}`) and hydrates `draft` JSON for `ProfileEditor`.
  - Initial `useEffect` (Line 21): Loads `/profiles` and `/jobs`, picks saved `cid` (or first profile), and calls `refresh(id)`.
  - Theme `useEffect` (Line 22): Syncs `document.documentElement.dataset.theme` (`'dark'` / `'light'`).
- **Lines 23–29 (Action Handlers):**
  - `go(v)` (Line 23): Switches active page, closes mobile drawer, and auto-refreshes backend state for data-driven pages.
  - `select(id)` (Line 23): Switches active candidate, saves to `localStorage`, resets `review`/`detail`/`drawer`, and refreshes.
  - `saved(j)` (Line 24): Uses a `saveLock` ref to prevent double-clicks; toggles bookmark via `POST /saved` or `DELETE /saved/{id}` with optimistic local `apps` update before calling `refresh()`.
  - `doMatch()` (Line 24): Calls `POST /matching` with `{candidate_id: cid, mode, explain_with_llm: aiExplain}`, refreshes, and navigates to **AI Recommendations**.
  - `doSwipe(j, action)` (Line 25): Calls `POST /discovery/swipe` (`'save'` or `'skip'`) and refreshes.
  - `filtered` & `next` (Line 26): Client-side domain/work-mode filtering and next unswiped/untracked match selection.
  - `createProfile` (Line 27), `upload` (Line 28 — asks `confirm()` consent before sending resume text to Groq), `changeStatus` (Line 29 — confirms real submission for `'Applied'`, prompts optional timestamp for `'Interview'`/`'Assessment'`).
- **Lines 30–32 (Shell, Sidebar, Header & Empty Welcome):**
  - `resumePanel` (Line 31): Reusable block rendered both on **Resume & Portfolio** and inside the right-hand **Portfolio** slide-over drawer.
  - Sidebar (Line 32): Brand header (`CareerAssistantAI`), grouped `nav` buttons, footer avatar (`CA` fallback).
  - Header (Line 32): Mobile menu toggle, breadcrumb, theme toggle, Portfolio drawer button, candidate switcher `<select>`.
  - Welcome screen (Line 32): Shown when `!p` (no candidate created yet).
- **Lines 33–42 (The 13 Module Views):**
  - Line 33: **Modules 9–12 (`CareerStudio`)** — remounted via `key={cid + ':' + page + ':' + studioJob}` when switching candidate, page, or role.
  - Line 34: **Module 1 (`Overview`)** — Hero card with **Find my internships** CTA, 4 metric tiles (`Profile readiness`, `Ranked matches`, `Saved roles`, `Active applications`), top 3 recommendations, and up to 4 upcoming events.
  - Line 35: **Module 2 (`My Profile`)** — `ProfileEditor` form + collapsible raw JSON editor; `PATCH /profiles/{cid}` invalidates old matches.
  - Line 36: **Module 3 (`Resume & Portfolio`)** — `resumePanel` + extraction review panel using `ProfileEditor` (`preferences={false}`) and **Confirm & activate** button (`POST /profiles/{cid}/active-resume`).
  - Line 37: **Module 4 (`Discover Internships`)** — Hybrid/Semantic/Keyword search bar, domain/work-mode filters, `Grid` / `List` / `Swipe` segmented toggle. Swipe mode supports pointer drag (`|deltaX| > 70px`), Skip/Save buttons, and **Undo last swipe**.
  - Line 38: **Module 5 (`AI Recommendations`)** — Displays ranked `JobCard` grid with **Refresh matches**.
  - Line 39: **Module 6 (`Saved Opportunities`)** — Filters `apps` where `a.bookmarked && a.job`.
  - Line 40: **Module 7 (`Application Tracker`)** — Renders `<Tracker key={cid} ... />`.
  - Line 41: **Module 8 (`Deadlines & Calendar`)** — Custom CSS 7-column month grid matching `events` by ISO date prefix (`e.start.startsWith(day)`), plus **Add a reminder** form (`POST /calendar/events`) and delete button (`DELETE /calendar/events/{id}`).
  - Line 42: **Module 13 (`Settings`)** — Retrieval mode `<select>`, `aiExplain` opt-in checkbox, theme toggle, and **Create another candidate** form.
- **Line 43 (Slide-over Drawers):**
  - Job Detail Drawer: Full description, required skills, responsibilities, education/experience, compatibility `Ring`, deterministic `explanation`, optional `ai_explanation`, matched/missing skill chips, per-component `<progress>` bars, **Prepare for this role** CTA (sets `studioJob` and jumps to `Skill Gap Analysis`), Save toggle, and external link (only rendered when `source_verification_status === 'verified' && posting_status === 'open' && application_url`).
  - Portfolio Drawer: Reuses `resumePanel`.
- **Line 45:** Mounts `<App />` via `createRoot`.

---

## 4. `frontend/src/ProfileEditor.tsx` (Lines 1–5)

**Purpose:** Schema-driven structured editor reused on **My Profile** (`preferences={true}`) and **Resume Review** (`preferences={false}`).

- **Line 4:** Defines controlled updaters `update(k, v)`, `text(k, label, type)` for scalar inputs, and `list(k, label)` which joins/splits comma-space-separated string arrays (`', '`).
- **Line 5:**
  - Renders 4 sections: **Personal information** (`full_name`, `email`, `phone`, `location`, `summary`), **Skills & certifications**, dynamic repeating arrays (**Education**, **Experience**, **Projects** with Add/Remove buttons; project `technologies` uses comma-space splitting), and optional **Career preferences** (`domains`, `roles`, `locations`, `work_modes`).

---

## 5. `frontend/src/CareerStudio.tsx` (Lines 1–705)

**Purpose:** Unified AI Career Studio hosting Modules 9–12 (`Skill Gap Analysis`, `Application Customization`, `Interview Preparation`, `Career Assistant`).

- **Lines 11–71 (`MarkdownResponse`):** Safely renders Groq Markdown responses via `react-markdown` + `remark-gfm`. Converts HTML `<br>` tags to `\n\n` and applies styled custom components (`md-h1/h2/h3`, `md-list`, `md-quote`, scrollable `md-table-wrapper`, `md-code-block`, external links with `rel="noopener noreferrer"`).
- **Lines 73–107 (State & Setup):** Local state for `job`, `tab`, `result`, `busy`, `error`, `consent`, `message`, `history`, `conversation` (`crypto.randomUUID()`), `compareIds` (up to 5 roles), `intent`, and `saved`.
- **Lines 108–147 (`run(action)`):** Unified `POST /m3/{action}` dispatcher. For `assistant`, appends user + assistant messages to local `history` and clears the input; for `gaps`, `materials`, `interview`, and `mock`, stores payload in `result`.
- **Lines 149–160 (`download(name, text)`):** Client-side Blob download helper generating `resume.txt` / `cover_letter.txt` and revoking the object URL after 1 second.
- **Lines 166–304 (Scoped CSS):** Inline `<style>` block styling `.markdown-content` tables, code blocks, blockquotes, and lists using CSS custom properties (`--text`, `--line`, `--teal`, `--teal-light`, `--surface`) so dark mode works automatically.
- **Lines 306–389 (Header, Tabs, Role Picker & Consent Gate):** Tab switcher, role `<select>`, synthetic provenance label, and mandatory Groq **consent checkbox** (hidden on `gaps` because gap analysis is 100% deterministic).
- **Lines 391–448 (Skill Gap Analysis tab):** Button calls `run('gaps')`; renders compatibility score summary and responsive `.studio-grid` cards displaying `category`, `item`, `evidence`, `why`, and `recommendation`.
- **Lines 450–532 (Application Materials tab):** Calls `run('materials')`; displays editable `<textarea>` editors for `resume` and `cover_letter`, per-file download buttons, **Attach reviewed materials to tracker** (`POST /m4/materials`), and Markdown-rendered `suggestions`.
- **Lines 534–558 (Interview Preparation tab):** Calls `run('interview')` for a Markdown preparation plan and always mounts `<InterviewPractice key={cid + ':' + job} ... />` when a role is selected.
- **Lines 560–702 (Career Assistant tab):** Task `intent` selector (`guidance`, `gaps`, `materials`, `interview`), multi-select `compareIds` (capped at 5), **New conversation** reset (fresh UUID), chat history with collapsible `<details>` panels for `agent_output` and retrieved `sources` + `retrieval_mode`, and message submit form.

---

## 6. `frontend/src/InterviewPractice.tsx` (Lines 1–10)

**Purpose:** Interactive 5-question mock interview UI with persisted progress and 100-point rubric breakdown.

- **Line 3:** Human-readable labels for the 4 rubric axes (`accuracy`, `relevance`, `depth`, `clarity`).
- **Lines 5–6:** On mount (or `cid`/`job` change), fetches `GET /m4/interview/{cid}/{job}` with an `active` cancellation flag to avoid stale state updates; positions `index` at the next unanswered question (`Math.min(v.answers.length, 4)`).
- **Line 7 (`run(action)`):** Calls `POST /m4/interview/start` or `POST /m4/interview/answer` (passing `session_id` and `question_index`).
- **Lines 8–9 (Render):** Displays answered count (`X / 5`), running/final average (`/ 100`), progress bar, numbered question tabs (future unanswered questions disabled to enforce sequential order), collapsible hint (`q.guidance`), answer submission `<form>`, post-grading rubric bars (`scores[k]/max`), strengths, improvements, model answer, and completion banner highlighting the lowest-scoring question to review.

---

## 7. `frontend/src/Tracker.tsx` (Lines 1–11)

**Purpose:** 11-stage drag-and-drop Kanban board with reminders, filtering, sorting, and inline application editing.

- **Lines 3–5:** Defines `terminal = ['Offer', 'Rejected', 'Withdrawn']` and local UI state (`query`, `filter`, `sort`, `job`, `draft`, `error`, `busy`).
- **Lines 6–7 (Reminders Engine):** Computes `localToday` and a 7-day `end` horizon; flattens active applications' `deadline`, `interview_date`, and `follow_up` fields where `date <= end`, sorts chronologically, and tags past dates as `(overdue)`.
- **Line 8 (`shown` Filter & Sort):** Filters by status bucket (`Active`, `Completed`, or exact stage) and free-text search across company, role, dates, and notes; sorts by `deadline` or `application_date` (pushing blank dates to `'9999'`).
- **Line 10 (Render):**
  - 6 KPI metric tiles (`Total`, `Active`, `Due / overdue`, `Interviews`, `Offers`, `Rejected`).
  - Reminders list, quick **Add to tracker** dropdown (`POST /saved`), search/filter/sort controls.
  - Inline edit form (`draft`) submitting `PATCH /applications/{id}` (confirms real submission when setting status to `'Applied'`).
  - Drag-and-drop Kanban columns (`onDragStart` stores `a.id`, `onDrop` opens the edit form pre-populated with the target `status`). Each card shows collapsible **Role details & materials** (including `tailored_resume` and `cover_letter`) and **Remove bookmark** (`DELETE /saved/{id}`).

---

## 8. `frontend/src/style.css` (Lines 1–9)

**Purpose:** Complete design system, responsive layout, and dark mode tokens using pure CSS (no Tailwind).

- **Line 1:** Imports `DM Sans` (body) and `Manrope` (headings/brand) from Google Fonts.
- **Line 2:**
  - Light theme tokens on `:root`: `--bg: #f8f9f6`, `--surface: #fff`, `--text: #182522`, `--muted: #64746f`, `--teal: #176b65`, `--teal-light: #e3f1ee`, `--line: #e2e8e4`, `--blush: #f3e4e8`.
  - Shell layout: `.shell` uses CSS Grid `256px minmax(0, 1fr)`; `.sidebar` uses `overflow-y: auto; overflow-x: hidden`; `.brand` uses `white-space: nowrap; font: 800 15.5px 'Manrope'` so `CareerAssistantAI` stays on one line without clipping or scrollbars.
  - Components: `.hero` banner with orbital circles, `.metrics` 4-column grid, `.job-grid` auto-fill cards, `.ring` circular gauge, `.swipe-wrap` stacked card shadow, `.board` 7-column scrollable Kanban, `.calendar` 7-column grid, `.overlay` / `.drawer` slide-over panels with `@keyframes enter`, `.spinner` animation.
  - Dark theme overrides under `[data-theme=dark]` swapping surface/text/teal/blush variables cleanly.
- **Lines 3–4 (Responsive Breakpoints):** `@media(max-width:1100px)` narrows sidebar to `220px` and `.brand` to `14px`; `@media(max-width:760px)` collapses sidebar to an overlay drawer, stacks forms, and reduces metrics to 2 columns.
- **Line 5:** `@media(prefers-reduced-motion:reduce)` disables transitions/animations.
- **Lines 6–9:** Scoped styling for `.profile-editor`, `.career-studio`, `.save-toggle`, `.practice-panel`, `.practice-stats`, `.practice-score`, and `.practice-rubric`.

---

## 9. Complete Frontend Action → Backend Endpoint Map

| Frontend File & Action | HTTP Method & Endpoint | Request Payload / Params | Backend Handler (`backend/main.py`) |
|---|---|---|---|
| `main.tsx` bootstrap | `GET /api/profiles`, `GET /api/jobs` | — | `profiles()` (L102), `jobs()` (L167) |
| `main.tsx` `refresh(id)` | `GET /api/profiles/{id}`, `/dashboard/{id}`, `/applications/{id}`, `/calendar/{id}`, `/profiles/{id}/resumes`, `/portfolio/{id}`, `/discovery/{id}` | Path `id` | `read`, `dashboard`, `applications`, `calendar`, `resumes`, `portfolio`, `discovery` |
| `main.tsx` `createProfile` | `POST /api/profiles` | `{full_name, email}` | `create()` (L104) |
| `main.tsx` Save profile | `PATCH /api/profiles/{cid}` | `ProfileEdit` JSON | `edit()` (L110) |
| `main.tsx` `upload(file)` | `POST /api/profiles/{cid}/resume` | `FormData(file)` | `upload()` (L123) |
| `main.tsx` Download resume | `GET /api/profiles/{cid}/resumes/{rid}/download` | Path `cid`, `rid` | `download()` (L143) |
| `main.tsx` Confirm & activate | `POST /api/profiles/{cid}/active-resume` | `{resume_id, reviewed}` | `activate()` (L152) |
| `main.tsx` Search internships | `POST /api/search` | `{query, mode, filters, limit: 60}` | `find()` (L173) |
| `main.tsx` `doMatch()` | `POST /api/matching` | `{candidate_id, mode, explain_with_llm}` | `matching()` (L175) |
| `main.tsx` `doSwipe()` | `POST /api/discovery/swipe` | `{candidate_id, job_id, action}` | `swipe()` (L255) |
| `main.tsx` Undo last swipe | `POST /api/discovery/{cid}/undo` | Path `cid` | `undo()` (L264) |
| `main.tsx` / `Tracker.tsx` Save | `POST /api/saved` | `{candidate_id, job_id}` | `save()` (L204) |
| `main.tsx` / `Tracker.tsx` Unsave | `DELETE /api/saved/{aid}` | Path `aid` | `unsave()` (L226) |
| `main.tsx` / `Tracker.tsx` Edit app | `PATCH /api/applications/{aid}` | `ApplicationEdit` JSON | `update_application()` (L230) |
| `main.tsx` Add/Delete event | `POST /api/calendar/events`, `DELETE /api/calendar/events/{eid}` | `Event` JSON / Path `eid` | `add_event()` (L286), `delete_event()` (L297) |
| `main.tsx` Add/Delete portfolio | `POST /api/portfolio`, `DELETE /api/portfolio/{pid}` | `Portfolio` JSON / Path `pid` | `add_portfolio()` (L303), `delete_portfolio()` (L313) |
| `CareerStudio.tsx` `run('gaps')` | `POST /api/m3/gaps` | `CareerRequest` | `m3_gaps()` (L342) |
| `CareerStudio.tsx` `run('materials')` | `POST /api/m3/materials` | `CareerRequest` (`consent: true`) | `m3_materials()` (L344) |
| `CareerStudio.tsx` Attach materials | `POST /api/m4/materials` | `{candidate_id, job_id, resume, cover_letter}` | `attach_materials()` (L380) |
| `CareerStudio.tsx` `run('interview')` | `POST /api/m3/interview` | `CareerRequest` (`consent: true`) | `m3_interview()` (L346) |
| `CareerStudio.tsx` `run('assistant')` | `POST /api/m3/assistant` | `CareerRequest` w/ `conversation_id`, `job_ids`, `intent` | `m3_assistant()` (L352) |
| `InterviewPractice.tsx` load | `GET /api/m4/interview/{cid}/{jid}` | Path `cid`, `jid` | `latest_practice()` (L415) |
| `InterviewPractice.tsx` start | `POST /api/m4/interview/start` | `CareerRequest` (`consent: true`) | `start_practice()` (L396) |
| `InterviewPractice.tsx` answer | `POST /api/m4/interview/answer` | `PracticeAnswer` (`session_id`, `question_index`, `message`) | `answer_practice()` (L401) |
