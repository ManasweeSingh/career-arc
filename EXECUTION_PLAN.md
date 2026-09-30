# 12-Week Execution Plan: AI Career Coach

**Budget:** 5-6 days/week, 2-4 hrs/day (about 10-20 hrs/week, 120-240 hrs total).
**Ticket sizes:** S = under 1 hr, M = 1-2 hrs, L = 2-4 hrs (one session). Anything larger must be split before starting.
**Ticket format:** `ID | Title | Size | Done when...`

**Product identity:** an **AI Career Coach**. It builds an understanding of the user's career profile, compares it with their target career, identifies gaps, gives personalized guidance with explanations, helps them practice through assessments and interviews, and adapts its recommendations from evidence of progress. It is **not** a weekly study planner: weekly, monthly and 90-day plans are *outputs* the coach can generate.

**Product loop and where it is built**

| Loop stage | Built in |
|---|---|
| Understand (career profile, target career) | Week 2; extended by resume ingestion in Week 7 |
| Assess (skills, quizzes, interviews) | Weeks 3, 4, 6, 8, 9 |
| Analyze (gap analysis, readiness) | Week 2 (v1); refreshed in Weeks 3, 4, 8 |
| Advise (AI Career Coach, recommendations) | Weeks 5, 8 |
| Practice (quizzes, mock and coding interviews) | Weeks 4, 6, 8, 9 |
| Measure (career progression analytics, evaluation) | Week 10 |
| Adapt (recommendations react to evidence) | Weeks 5, 8, 10 |

**Hard gates**
- End of Week 6: usable, deployable MVP. Feature freeze on new major areas until stable.
- End of Week 9: feature-complete. No new features after this.
- Weeks 10-12: evaluation, hardening, deployment, docs only.

**Ticket rules**
- Every ticket ends with its tests written and passing, and the Definition of Done from `AGENTS.md` met.
- Each ticket is one commit (or one small PR): `feat(scope): summary` / `fix` / `test` / `docs` / `chore`.
- No ticket starts until the previous milestone gate is green.

---

## Stack decisions (locked in Week 1, do not revisit)

These fill the gaps in the spec using well-known libraries, not new frameworks.

| Concern | Choice |
|---|---|
| Frontend | Next.js (App Router), TypeScript, Tailwind CSS, `shadcn/ui` for primitives |
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic |
| DB | PostgreSQL 16 + pgvector |
| Redis use | Rate limiting, caching, background job queue (ARQ or RQ; pick one) |
| Auth | Email + password (argon2), JWT access token + refresh token in httpOnly cookies |
| LLM | **One provider only** (decide in W5-01; keep it behind a single `llm/` module) |
| Code sandbox | Self-hosted Judge0 in Docker (avoids writing your own sandbox) |
| Testing | pytest + httpx (backend), Vitest + Testing Library (frontend), Playwright (few e2e) |
| Lint/format | Ruff + mypy (backend), ESLint + Prettier + `tsc --noEmit` (frontend) |
| Editor widget | Monaco Editor (Week 9) |

---

# WEEK 1: Foundation

**Goal:** A user can register, log in, and access a protected dashboard.

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W1-01 | Monorepo scaffold (`/frontend`, `/backend`, `/infra`, `/docs`), `.gitignore`, `.editorconfig`, LICENSE | S | Repo pushed; folder layout documented in README |
| W1-02 | Copy `AGENTS.md` to root, add `CLAUDE.md` / `.cursor/rules` pointers | S | Agent reads rules on a fresh session |
| W1-03 | FastAPI skeleton: app factory, config via pydantic-settings, `/health` | M | `GET /health` returns 200; config loads from `.env` |
| W1-04 | Next.js + TS + Tailwind scaffold, base layout, ESLint/Prettier | M | `npm run build` and `tsc --noEmit` pass |
| W1-05 | Docker Compose: postgres (pgvector image), redis, backend, frontend | M | `docker compose up` brings the full stack up from scratch |
| W1-06 | `.env.example` and env validation (fail fast on missing vars) | S | App refuses to boot with a clear error if a var is missing |
| W1-07 | SQLAlchemy + Alembic setup, first migration (`users` table) | M | `alembic upgrade head` works on an empty DB |
| W1-08 | Register endpoint (validation, argon2 hash, unique email) | M | Tests: success, duplicate email, weak password, bad email |
| W1-09 | Login + refresh + logout endpoints (httpOnly cookies) | L | Tests: valid/invalid creds, expired token, logout clears cookie |
| W1-10 | `get_current_user` dependency and protected `/me` route | S | 401 without cookie; 200 with valid session |
| W1-11 | Frontend: register and login pages with form validation and error states | L | Errors from the API render inline; loading state on submit |
| W1-12 | Frontend: auth middleware, protected `/dashboard` shell, logout button | M | Unauthenticated visit redirects to `/login` |
| W1-13 | GitHub Actions CI: lint + typecheck + backend tests + frontend tests | M | CI green on PR; badge in README |
| W1-14 | Pre-commit hooks (ruff, prettier) and a `Makefile` (`make up`, `make test`, `make lint`) | S | One-command dev workflow documented |

**Gate:** Register, log in, and see the dashboard through the running Docker stack. CI green. README quickstart works on a clean clone.

---

# WEEK 2: Profile + Goals

**Goal:** A user builds a career profile, sets a target career, and sees an initial gap analysis (strengths, gaps, readiness) with a roadmap derived from it.

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W2-01 | Data model: `profiles` (incl. career preferences, target companies, resume text), `education`, `experiences`, `projects`, `skills`, `user_skills`, `role_requirements`, `goals`, `milestones` + migration | M | Migration applies and rolls back cleanly |
| W2-02 | Seed data: 30-50 skills across 3-4 target roles (e.g. Backend, Frontend, ML/AI Eng, Data) plus role requirement profiles (required skills, target level, weight, expected evidence type) | M | `make seed` is idempotent |
| W2-03 | Career profile CRUD API (current role, experience level, career preferences, weekly hours, education, experiences, projects, resume text) | L | Tests incl. ownership checks (user A cannot edit user B) |
| W2-04 | User skills API (add/remove self-rated skills, level 1-5, optional link to the project/experience that evidences it) | M | Validation and tests done |
| W2-05 | Goals API (create/read/update/archive; target role, target companies, target date, priority) | M | Tests incl. invalid dates |
| W2-06 | Roadmap generator v1: **deterministic** milestones derived from the W2-11 gap analysis for the target role (a coach *output*; no LLM yet; depends on W2-11) | L | Same input gives same roadmap; unit tests on the generator |
| W2-07 | Milestones API (list, mark complete, reorder) | M | Progress % derived correctly |
| W2-08 | Onboarding wizard UI (4 steps: background [education, experience], skills and projects, target career and companies, optional resume paste) | L | Can be resumed later; validates each step; skippable steps handled |
| W2-09 | Career target page (target role, strengths, gaps, readiness, derived roadmap milestones; empty/loading/error states) | L | Matches API; a11y labels on interactive elements |
| W2-10 | Redirect logic: new users go to onboarding until complete | S | e2e test: register, onboard, dashboard |
| W2-11 | Career gap analysis engine v1 (`career/`): **deterministic** comparison of profile vs. role requirements → strengths, skill gaps, experience gaps, evidence gaps (skill claimed with no project/experience), plus a role-fit/readiness score with documented weights. Interview and resume gaps are reported as "not yet assessed" until Weeks 6-8. Parametrized by role so it can also rank roles by fit | L | Unit tests with fixtures; same input gives same output; each finding carries `reason` and `evidence` fields |
| W2-12 | Gap analysis API + snapshots (`GET /gap-analysis?role=`; role-fit ranking across seeded roles; persisted, versioned snapshot) | M | Tests incl. ownership; supports "what career should I target?" for users without a target |

**Cut list if behind (in order):** role-fit ranking across roles (W2-12), project entries in onboarding, evidence-gap detection (keep skill and experience gaps).
**Gate:** Full flow from register through career profile, target career, and gap overview with derived roadmap works. Run tests, update docs, tag `v0.2`.

---

# WEEK 3: Skill Assessment

**Goal:** The system identifies strengths and weaknesses from assessed evidence (not just self-ratings) and feeds it into the career gap analysis.

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W3-01 | Data model: `questions`, `question_options`, `assessments`, `assessment_answers`, `skill_scores` + migration | M | Applied cleanly |
| W3-02 | Question schema and JSON authoring format (skill, difficulty 1-3, type, explanation, tags) | S | Schema documented and validated on import |
| W3-03 | Author question bank: **150+ MCQs** (about 5 per skill, mixed difficulty), stored as JSON/YAML in repo | L x3 | Import script validates all rows; can use LLM to draft, but a human reviews each |
| W3-04 | Import command + tests (rejects malformed questions, duplicate IDs) | M | `make seed-questions` idempotent |
| W3-05 | Assessment session API: start, next question, submit answer, finish | L | State persists across page reloads |
| W3-06 | Question selection v1: balanced across the target role's skills, by difficulty | M | Unit tests on selection logic |
| W3-07 | Scoring service: per-skill score (difficulty-weighted), confidence, overall | L | Unit tests with known fixtures |
| W3-08 | Skill profile API (assessed level per skill alongside self-rating, gap vs target role) | M | Returns strengths/weaknesses ranking; assessed evidence takes precedence over self-ratings |
| W3-09 | Assessment UI (question card, progress, submit, resume) | L | Keyboard accessible; loading/error handled |
| W3-10 | Skill profile page (radar or bar chart, top strengths/gaps) | L | Empty state for users with no assessment |
| W3-11 | Basic analytics: score history per skill (table `skill_score_snapshots`) and readiness history (reuses gap analysis snapshots) | M | New snapshot per assessment |

**Gate:** New user completes assessment and sees a correct skill profile. Gap analysis uses assessed scores (small ticket W3-12, M: update the W2-11 engine to prefer assessed evidence and record the evidence source per finding; the roadmap regenerates from the refreshed analysis).

---

# WEEK 4: Quiz Engine

**Goal:** Users take quizzes and get personalized follow-ups, and quiz results become career evidence.

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W4-01 | Data model: `quizzes`, `quiz_attempts`, `quiz_attempt_answers` + migration | M | Applied |
| W4-02 | Quiz creation API (by skill / by weakest skills / mixed; length; difficulty) | M | Validation done |
| W4-03 | Question selection v2: avoids recent repeats, prioritizes weak skills | L | Unit tests, deterministic with a seed |
| W4-04 | Answer evaluation + explanation payload (correct, chosen, why) | M | Tests for all question types |
| W4-05 | Adaptive difficulty v1: rule-based (raise after N correct, lower after N wrong, per skill) | L | Unit tests on state transitions |
| W4-06 | Follow-up question logic: after a wrong answer, queue a related easier question | M | Tests |
| W4-07 | Attempt history API (paginated, filter by skill/date) | M | Pagination tests |
| W4-08 | Quiz UI: configure, take, per-question feedback, summary screen | L | Loading/error/empty states |
| W4-09 | Attempt history + review-mistakes page | M | Can re-open any past attempt |
| W4-10 | Update skill scores from quiz results (weighted moving average) and refresh the gap analysis snapshot | M | Unit tests; snapshots recorded; gap analysis reflects new evidence |
| W4-11 | Expand question bank to 250+ (fill weak skills) | L | Coverage report: each skill has 8+ Qs |

**Gate:** Take 3 quizzes; difficulty adapts; skill scores and the gap analysis change sensibly; history is correct.

---

# WEEK 5: AI Career Coach (highest-risk week; see cut list)

**Goal:** A context-aware career advisor that knows the user's profile, target, gaps and performance, and can explain what to do next and why.

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W5-01 | **Decision:** pick the single LLM provider; write `llm/client.py` wrapper (retries, timeout, error mapping, token/latency logging hook) | M | All LLM calls go through this one module |
| W5-02 | Prompt management: prompts in versioned files, not inline strings | S | Prompt version logged with each call |
| W5-03 | Structured output layer: Pydantic schemas, validate and retry-once on malformed output | M | Tests with mocked malformed responses |
| W5-04 | Coach tools (function calling): `get_career_profile`, `get_goal`, `get_skill_profile`, `get_gap_analysis`, `get_role_fit`, `get_assessment_results`, `get_quiz_performance`, `get_recommendations`, `get_roadmap` (`get_interview_performance` is added in Week 6 with the first mock interview) | L | Each tool unit-tested; tools are read-only and scoped to the current user; coach prompt requires tool use before career advice |
| W5-05 | Data model: `conversations`, `messages`, `memory_facts` + migration | M | Applied |
| W5-06 | Coach chat endpoint with streaming (SSE) | L | Handles disconnects, timeouts, provider errors gracefully |
| W5-07 | Basic conversation memory: last N messages + rolling summary | M | Summary regenerates past a threshold; tested |
| W5-08 | Recommendation engine v0 (`career/`): **deterministic** ranker over gap analysis output → typed recommendations (learn, assess, practice, project, resume), each stored with `why` and evidence; exposes per-skill priority scores so the coach can compare "skill A vs skill B"; LLM only phrases the explanation | L | Ranking unit-tested and deterministic; every recommendation has a non-empty `why` and evidence; schema-validated |
| W5-09 | Guardrails: system prompt scope limit (career coaching only), prompt-injection basics, max input length | M | Tests with adversarial prompts |
| W5-10 | Coach chat UI (message list, streaming, retry, error state) | L | Works on refresh; conversation list |
| W5-11 | LLM cost control: per-user daily limit via Redis | S | 429 with a friendly message |
| W5-12 | Explainability: coach answers "Why are you recommending this?" and "Am I ready for my target role?" from stored recommendation rationale and gap analysis (tool: `explain_recommendation`) | M | Answers cite real profile/gap data; tests with fixtures |

**Cut list if behind (in order):** rolling summary, conversation list UI, recommendation cards (keep as plain text), `get_role_fit` and the dedicated `explain_recommendation` tool (fall back to reading the stored `why`). Never cut: the gap-analysis-grounded tools and the stored `why`.
**Gate:** Ask "Am I ready for my target role?" and "What should I focus on right now, and why?" and get answers that visibly use the user's real profile, gaps, scores and goal.

---

# WEEK 6: MVP Release

**Goal:** Stable, deployable MVP. **No new major features.** The dashboard shows career intelligence, not a task calendar.

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W6-01 | Basic mock interview v1 (technical or behavioral, chosen by `type`): LLM-generated role-based question, user text answer, LLM feedback with per-dimension scores (structured); add the `get_interview_performance` coach tool | L | Stored in `interview_sessions` with per-dimension scores; schema-validated |
| W6-02 | Mock interview UI (question, answer box, feedback screen, history) | L | Loading/error handled |
| W6-03 | Career intelligence dashboard: target career, current profile snapshot, strengths, top career gaps, readiness score and trend, recent assessment/quiz/interview performance, top personalized recommendations with a "Why?" link, AI Coach entry point (no calendar or weekly task view) | L | All widgets have empty states; every recommendation shows its `why`; readiness matches the gap analysis |
| W6-04 | Goal tracking polish: roadmap milestone completion linked to gap closure (the roadmap is a coach output, secondary on the dashboard) | M | Tests |
| W6-05 | E2E test suite (Playwright): register, onboard, assess, quiz, coach, interview | L | Runs in CI |
| W6-06 | Bug bash: fix all P0/P1 issues found | L | Zero known P0/P1 |
| W6-07 | Staging deploy (single cheap platform, e.g. Fly.io/Render + managed Postgres) | L | MVP reachable at a public URL |
| W6-08 | Docs: README quickstart, env vars, architecture sketch v1 | M | A fresh dev can run it from README alone |
| W6-09 | Tag `v0.6-mvp`; write a "known limitations" list | S | Tag pushed |

**Gate (MVP freeze):** Complete a full user journey on the deployed staging without errors: build a profile, see gaps and readiness, assess, quiz, get recommendations with reasons, ask the coach, do a mock interview.

---

# WEEKS 7-8: Advanced AI

**Goal:** A significantly more intelligent career coach: grounded in RAG with citations, remembering career facts, running adaptive interviews, understanding the resume and job descriptions, and producing evidence-driven recommendations.

## Week 7: RAG foundation

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W7-01 | Enable pgvector; `documents`, `document_chunks` (with embedding column, HNSW index) + migration | M | Vector similarity query works |
| W7-02 | Embedding service (single provider/model; batching; retries) | M | Mocked in tests |
| W7-03 | Chunking pipeline (size/overlap config, metadata: source, title, section) | M | Unit tests on edge cases (empty, huge, unicode) |
| W7-04 | Curated knowledge base ingestion: 30-60 markdown docs (interview guides, role roadmaps, concept notes, career guidance, role requirement explainers, project ideas by role, resume guidance) | L | `make ingest-kb` idempotent |
| W7-05 | Retrieval service: top-k, similarity threshold, metadata filters, returns citations | L | Unit + integration tests |
| W7-06 | Coach uses RAG as a tool (`search_knowledge`), answers cite sources | L | Response includes source references |
| W7-07 | User document upload API (PDF/TXT/MD; document kind: resume, job_description or other; size and type limits; virus/MIME checks; async ingest via queue) | L | Rejects bad files; status endpoint |
| W7-08 | Upload UI (drag-drop, status, delete document) | M | Deleting removes chunks and embeddings |
| W7-09 | Per-user isolation in retrieval (user docs visible only to the owner) | M | **Security test: cross-user retrieval must fail** |
| W7-10 | Resume ingestion: parse an uploaded resume (reuses the W7-07 pipeline, kind `resume`) into structured suggestions (education, experience, projects, skills); the user reviews and confirms before anything merges into the career profile | L | Structured output schema-validated; nothing merged without confirmation; resume text never logged |
| W7-11 | Job description intake: user pastes JD text (no scraping, no job-board features) → structured requirements (required/preferred skills, level, responsibilities); can be set as the comparison target | M | Schema-validated; per-user isolation test |

## Week 8: Memory, interviews, recommendations

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W8-01 | Improved memory: extract durable career facts (preferences, weaknesses, goals, target companies) into `memory_facts` with embeddings | L | Dedup/update logic; unit tests |
| W8-02 | Memory retrieval in coach context; user can view and delete memories | L | Delete is honored immediately |
| W8-03 | Interview follow-up questions (adaptive: probes weak parts of the previous answer) | L | Structured output; max depth limit |
| W8-04 | Interview evaluation rubrics: technical (correctness, depth, clarity, examples) and behavioral (STAR structure, specificity, impact, reflection), with structured scores | L | Rubric versioned; tests with fixtures |
| W8-05 | Recommendation engine v1: extend the W5-08 ranker with interview performance, resume/JD gaps, recency and past recommendation outcomes (accepted, completed, dismissed, and whether the target skill improved); types: learn, assess, practice interview, improve project, improve resume (rule-based scoring; LLM only explains) | L | Deterministic ranking unit-tested; every recommendation keeps its `why` and evidence |
| W8-06 | Recommendations UI on dashboard and coach: "Why?" panel and accept/dismiss/complete actions (feeds outcome tracking) | M | Empty/loading/error states |
| W8-07 | Interview UI upgrade (technical and behavioral; multi-turn, rubric breakdown, history) | L | Works end-to-end |
| W8-08 | Regression pass and bug bash (run last, after W8-09 and W8-10) | M | E2E suite green |
| W8-09 | Resume and target-role/JD analysis: compare profile/resume against target-role or JD requirements (deterministic skill matching; LLM for evidence wording and improvement suggestions) → matching skills, missing skills, evidence gaps, prioritized resume improvements; results feed the gap analysis (resume gaps) and recommendations | L | Unit tests on matching logic; LLM output schema-validated; user isolation verified |
| W8-10 | Interview performance profile: roll up technical and behavioral per-dimension scores (coding joins in W9-12) into one profile; feeds the gap analysis (interview gaps) and recommendations | M | Unit tests on aggregation; gap analysis shows interview gaps |

**Cut list if behind (in order):** LLM-written resume improvement wording in W8-09 (keep deterministic matching), recommendations UI on the coach page (keep the dashboard), W8-07 UI polish, resume parsing polish (fall back to pasted resume text). JD file upload is out of scope (paste only). Never cut: per-user isolation tests, the stored `why` on recommendations.
**Gate:** Coach answers with citations; memory persists across sessions; interviews are multi-turn with rubric scores; resume/JD analysis surfaces matching skills, missing skills and evidence gaps; recommendations use interview and resume evidence and carry a `why`.

---

# WEEK 9: Coding Interview (second highest risk; see cut list)

**Goal:** A functional coding interview experience with a secure sandbox.

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W9-01 | Stand up Judge0 (self-hosted, Docker): no network, CPU/memory/time limits, isolated from the API network | L | Verified: infinite loop, fork bomb, and network call are contained |
| W9-02 | Backend `sandbox/` adapter (submit code, poll result, timeouts, error mapping); **API process never executes user code** | M | Unit tests with mocked Judge0 |
| W9-03 | Data model: `coding_problems`, `test_cases` (public and hidden), `coding_submissions` + migration | M | Applied |
| W9-04 | Problem library: 20-30 problems (easy/medium), Python only at launch (add JS only if time remains) | L x2 | Each has statement, starter code, 5+ tests incl. hidden |
| W9-05 | Run/submit API: run against public tests; submit against all; per-test verdicts, runtime | L | Hidden test inputs never sent to client |
| W9-06 | Monaco editor UI: problem panel, editor, run/submit, results panel | L | Loading/error states; keyboard accessible |
| W9-07 | Complexity analysis (LLM-assisted, structured; clearly labeled "estimated") | M | Schema-validated |
| W9-08 | AI code review (correctness, style, edge cases, improvements) | M | Structured output |
| W9-09 | Coding follow-up questions ("how would you optimize this?") | M | Uses submission context |
| W9-10 | Rate limits on run/submit (Redis) and size limits on code | S | Tests |
| W9-11 | Sandbox security review checklist (documented in `docs/security.md`) | M | Checklist signed off |
| W9-12 | Coding results feed the interview performance profile (correctness, complexity awareness, code quality) → interview gaps and recommendations | S | Profile includes coding dimensions; unit tests |

**Cut list if behind:** JS support, follow-up questions, complexity analysis (keep code review).
**Gate:** Solve a problem end to end; malicious code is contained; **FEATURE FREEZE begins.**

---

# WEEK 10: Analytics + AI Evaluation

**Goal:** Show career progression and readiness over time, and demonstrate measurable AI-system quality.

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W10-01 | Career progression analytics API + charts (skill progression, readiness score over time, gap closure) | L | Correct on seeded demo data |
| W10-02 | Performance trends (assessment, quiz and interview score trends and improvement rates; activity/streaks only as secondary context) | M | Tests |
| W10-03 | Weakness detection (persistent gaps, low skills, repeated mistakes, weak interview dimensions) | M | Unit tests |
| W10-04 | Recommendation outcome analytics (shown, accepted, completed, and whether the target skill or gap improved afterwards) | M | Events logged |
| W10-05 | LLM telemetry table: model, prompt version, tokens in/out, latency, cost estimate, error | M | Every LLM call logged |
| W10-06 | Admin-only (env-flag) metrics page or simple SQL views for latency/tokens/cost | M | **Not** an "enterprise admin platform": one internal page |
| W10-07 | Eval dataset v1: 50-100 labeled cases (coach Q&A, retrieval queries, interview answers, recommendation explanations) in `/evals` | L | Versioned in repo |
| W10-08 | RAG evaluation: hit rate@k, MRR, and citation correctness on the retrieval set | L | Script outputs a report |
| W10-09 | Response quality eval: rubric-based LLM-as-judge (calibrated against a hand-labeled subset) plus schema-validity rate and groundedness of coach/recommendation explanations in the user's real profile data | L | Report generated |
| W10-10 | Eval runner in CI (nightly or manual dispatch); results saved as artifacts | M | Regression threshold defined |
| W10-11 | `docs/evaluation.md` with baseline numbers and one before/after improvement | M | This is your interview talking point |

**Gate:** One command produces an eval report with real numbers.

---

# WEEK 11: Production Hardening (no new features)

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W11-01 | Backend test coverage audit; add tests for untested critical logic (auth, scoring, selection, retrieval isolation) | L | Coverage target on core modules (about 80%) |
| W11-02 | Security pass: OWASP Top 10 checklist, dependency audit (`pip-audit`, `npm audit`), secrets scan | L | Findings fixed or documented |
| W11-03 | Authorization audit: every endpoint checked for ownership/role | L | Test per resource type |
| W11-04 | Input validation audit (Pydantic constraints, upload limits, prompt length) | M | Fuzz-style tests on key endpoints |
| W11-05 | Global error handling: consistent error envelope, no stack traces to clients | M | Tests |
| W11-06 | Structured logging (JSON, request IDs, user IDs hashed, no PII/secrets/prompts with PII; never resume, JD or profile contents) | M | Log sample reviewed |
| W11-07 | Rate limiting on all sensitive routes (auth, LLM, upload, sandbox) | M | Tests |
| W11-08 | Security headers, CORS lockdown, cookie flags, CSRF review | M | Verified in a browser |
| W11-09 | DB optimization: indexes from `EXPLAIN ANALYZE` on slow queries; N+1 fixes; pool tuning | L | Before/after timings recorded |
| W11-10 | Performance: caching hot reads in Redis, frontend bundle check, image/font optimization | M | Lighthouse baseline recorded |
| W11-11 | Accessibility pass (keyboard, focus, contrast, ARIA, axe checks) | L | axe: zero critical issues on main pages |
| W11-12 | UI polish: consistent empty/loading/error states, responsive layout | L | Checklist per page |
| W11-13 | Load test smoke (e.g. k6/locust, small scale) | M | No crashes at target load |

**Gate:** Zero known P0/P1 bugs; security checklist complete.

---

# WEEK 12: Deployment + Portfolio

| ID | Ticket | Size | Done when |
|---|---|---|---|
| W12-01 | Production deployment (managed Postgres with pgvector, Redis, backend, frontend, Judge0 on a separate host/VM) | L | Public URL, HTTPS |
| W12-02 | Production config: secrets manager/env, migrations on deploy, backups enabled and restore tested | L | Restore drill done once |
| W12-03 | CI/CD: deploy on tag/merge to main after tests pass; rollback procedure documented | L | One successful automated deploy |
| W12-04 | Monitoring: uptime check, error tracking (e.g. Sentry free tier), basic dashboards, budget alert on LLM spend | M | Alert fires in a test |
| W12-05 | Demo data: seeded demo account with a realistic career profile, resume, gap analysis, assessment/quiz/interview history and recommendations | M | `make demo-data` |
| W12-06 | Architecture diagram + DB diagram (Mermaid in `/docs`) | M | Matches the real system |
| W12-07 | API docs (FastAPI OpenAPI, cleaned descriptions/examples) | M | `/docs` reviewed |
| W12-08 | Screenshots and demo video (2-3 min, script first) | L | Linked in README |
| W12-09 | README: overview (the AI Career Coach and its Understand → Assess → Analyze → Advise → Practice → Measure → Adapt loop), features, architecture, tech choices and *why*, setup, eval results, limitations | L | Reviewed by a friend |
| W12-10 | Resume bullets + 60-second and 3-minute interview pitch; list of "hard problems solved" | M | In `docs/portfolio.md` |
| W12-11 | Final regression, tag `v1.0` | S | Tag pushed |

**Gate:** A stranger can visit the URL, log in with the demo account, and use every major feature.

---

## Risk register

| Risk | Where | Mitigation |
|---|---|---|
| Question bank authoring eats time | W3-03, W4-11 | Draft with an LLM, review by hand, cap at 250. Quality over quantity |
| Too much AI in one week | W5 | Cut list above; keep tools read-only; ship streaming last |
| Sandbox security | W9 | Use Judge0, not custom; separate host/network in prod; verify containment tests |
| pgvector/embedding cost or slowness | W7 | Small curated KB; batch embeddings; cache |
| LLM cost overrun | W5+ | Per-user daily limits; budget alerts; cheap model for evals |
| Product drifts back into a weekly planner or generic chatbot | W5, W6 | Coach must call profile/gap tools before advising; dashboard reviewed against the identity guardrail in `AGENTS.md`; plans stay coach *outputs* |
| Weeks 2 and 7-8 are heavier with career-intelligence work | Weeks 2, 7-8 | Use the cut lists; JD stays pasted text; deterministic logic first, LLM wording last |
| Schedule slip | Any | Slip = cut OPTIONAL items per the rules; never cut tests, security, deployment, docs |

## Weekly rhythm (suggested)

- **Day 1:** Plan the week's tickets; check them against `AGENTS.md`.
- **Days 2-5:** One ticket per session; tests first for logic-heavy tickets.
- **Day 6:** Gate: run full tests, verify in Docker, fix critical bugs, update docs, commit and tag.
- **Day 7:** Rest.

If Day 6 fails the gate, the next week's first ticket is fixing it. Do not build on broken functionality.