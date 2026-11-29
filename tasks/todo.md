# Task Checklist: The Conversational Times — V1

Reference: [tasks/plan.md](./plan.md) | [PROJECT_SPEC.md](../PROJECT_SPEC.md)

---

## Task 1: Workspace Hygiene & FastAPI Project Scaffold

**Description:** Set up root `.gitignore` (excluding `.agents/`, `.env`, `.venv/`, `node_modules/`, `dist/`), create the Python FastAPI project skeleton in `backend/`, configure Pydantic settings, core domain schemas (`Article`, `ReadingPreference`, `ChatRequest`, `ChatChunk`), and expose `GET /api/health`.

**Acceptance criteria:**
- [x] `.gitignore` prevents committing `.env`, `.venv`, `node_modules`, `dist`, and `.agents/`
- [x] `backend/requirements.txt` includes `fastapi`, `uvicorn[standard]`, `google-genai`, `pydantic-settings`, `python-dotenv`, `pytest`, `httpx`
- [x] `GET /api/health` returns `200 OK` with `{ "status": "ok", "gemini_configured": <bool>, "model": "gemini-2.5-flash" }`

**Verification:**
- [x] Tests pass: `backend\.venv\Scripts\pytest -v`
- [x] Manual check: `uvicorn app.main:app` / `create_app()` boots cleanly without import errors

**Dependencies:** None

**Files likely touched:**
- `.gitignore`
- `backend/.env.example`
- `backend/requirements.txt`
- `backend/app/config.py`
- `backend/app/models.py`
- `backend/app/main.py`

**Estimated scope:** Medium (5 files + `.gitignore`)

---

## Task 2: Curated 6 Trending World Stories & Articles REST Endpoints

**Description:** Author `backend/app/data/articles.json` containing 6 grounded, late-November 2026 trending world stories across `Tech & AI`, `Markets`, `World`, and `Politics`, each with rich `source_context`, 3–4 tailored `starter_questions`, and pre-seeded `classic_editorial:standard` and `gen_z:quick` summaries. Implement `GET /api/articles` (with optional `?category=` filter) and `GET /api/articles/{slug}`.

**Acceptance criteria:**
- [ ] 6 curated stories load cleanly via Pydantic validation covering `Tech & AI`, `Markets`, `World`, and `Politics`
- [ ] `GET /api/articles` returns lightweight card metadata; `?category=` filters accurately (and handles `top_stories` / `for_you`)
- [ ] `GET /api/articles/{slug}` returns full story payload and returns `404` for unknown slugs

**Verification:**
- [ ] Tests pass: `backend\.venv\Scripts\pytest -v` covers list, category filter, valid slug, and 404

**Dependencies:** Task 1

**Files likely touched:**
- `backend/app/data/articles.json`
- `backend/app/services/store.py`
- `backend/app/routers/articles.py`
- `backend/app/main.py`
- `backend/tests/test_articles.py`

**Estimated scope:** Medium (5 files)

---

## Task 3: `LLMProvider` (`GeminiProvider`), Prompt Builders, Cache & Summarize Endpoint

**Description:** Implement the abstract `LLMProvider` protocol and `GeminiProvider` using `google-genai` (`gemini-2.5-flash`), Tone × Length prompt builders (matching exact word-count targets: Quick 120–240w, Standard 350–600w, Deep Dive 700+w), in-memory cache with graceful fallback to nearest seeded summary, and `POST /api/articles/{slug}/summarize`.

**Acceptance criteria:**
- [ ] Cache hit returns immediately without invoking Gemini
- [ ] Cache miss calls `LLMProvider.generate_summary`, stores result in cache, and returns `{ summary, cached, fallback, tone, length }`
- [ ] If `LLMProvider` raises an exception or key is missing, endpoint returns nearest seeded summary with `fallback: true` instead of `500`

**Verification:**
- [ ] Tests pass: `backend\.venv\Scripts\pytest -v` tests cache hit, cache miss + population, and graceful fallback via mocked `LLMProvider`

**Dependencies:** Task 2

**Files likely touched:**
- `backend/app/services/prompts.py`
- `backend/app/services/cache.py`
- `backend/app/services/llm_provider.py`
- `backend/app/routers/articles.py`
- `backend/tests/test_summarize.py`

**Estimated scope:** Medium (5 files)

---

## Checkpoint 1: After Tasks 1–3
- [ ] `backend\.venv\Scripts\pytest -v` passes all tests cleanly
- [ ] `/api/health`, `/api/articles`, `/api/articles/{slug}`, and `/api/articles/{slug}/summarize` verified

---

## Task 4: SSE Streaming Endpoints for Article Q&A & News Assistant (with Grounding)

**Description:** Implement `stream_chat` on `GeminiProvider` with `google_search` tool grounding and defensive citation extraction (`title`, `url`), plus SSE endpoints `POST /api/articles/{slug}/chat` (scoped to the story + active Tone) and `POST /api/assistant/chat` (cross-story briefing & news feeder + active Tone).

**Acceptance criteria:**
- [ ] Both endpoints stream valid SSE `data: {"type": "token" | "sources" | "done" | "error", ...}\n\n` events
- [ ] Article Q&A includes story `source_context` in system instructions and adapts to active `tone`
- [ ] News Assistant includes summaries/headlines of all 6 stories in context and adapts to active `tone`
- [ ] Grounding sources deduplicated and emitted cleanly in a `sources` SSE event

**Verification:**
- [ ] Tests pass: `backend\.venv\Scripts\pytest -v` verifies SSE chunk streaming, sources event extraction, and error handling with mocked `LLMProvider`

**Dependencies:** Task 3

**Files likely touched:**
- `backend/app/services/llm_provider.py`
- `backend/app/services/prompts.py`
- `backend/app/routers/chat.py`
- `backend/app/main.py`
- `backend/tests/test_chat.py`

**Estimated scope:** Medium (5 files)

---

## Checkpoint 2: Full Backend API Verified
- [ ] Complete `backend\.venv\Scripts\pytest -v` suite passes
- [ ] Backend server starts and serves OpenAPI docs cleanly

---

## Task 5: React + Vite + TypeScript + `shadcn` Light/Dark Foundation

**Description:** Scaffold `frontend/` with Vite (`react-ts`), Tailwind CSS, `Geist` + `Fira Code` fonts, dual Light/Dark monochrome CSS variables (`:root` + `.dark` matching `PROJECT_SPEC.md` Section 5.1), `ThemeContext` + `PreferencesContext` (`localStorage` persisted), TypeScript models, and REST/SSE API client (`vite.config.ts` proxying `/api` to `http://localhost:8000`).

**Acceptance criteria:**
- [ ] `npm run build` and `npm run lint` pass with zero errors
- [ ] Light and Dark theme tokens toggle cleanly on `<html>` and persist in `localStorage`
- [ ] `PreferencesContext` persists `{ tone, length }` in `localStorage` defaulting to `classic_editorial` + `standard`

**Verification:**
- [ ] Build succeeds: `npm run build` inside `frontend/`
- [ ] Tests pass: `npm test` verifies `PreferencesContext` & `ThemeContext` persistence

**Dependencies:** Task 1 (API contract alignment)

**Files likely touched:**
- `frontend/package.json`
- `frontend/vite.config.ts`
- `frontend/index.html`
- `frontend/src/index.css`
- `frontend/src/types/news.ts`
- `frontend/src/lib/api.ts`
- `frontend/src/context/PreferencesContext.tsx`

**Estimated scope:** Medium (split cleanly if needed, ~5-7 setup files)

---

## Task 6: Editorial Homepage, Masthead, Navigation Tabs, Reading Mode Bar & Story Cards

**Description:** Build the *NYT / Times*-inspired monochrome `shadcn` homepage: Masthead with Light/Dark theme toggle & `"Ask News Assistant"` button, NYT-style navigation tabs (`Top Stories`, `For You / Daily Briefing`, `Tech & AI`, `Markets`, `World`, `Politics`), prominent Reading Mode Bar (`Tone` + `Length` + optional `"Personalize"` quick-popover), and responsive `StoryCard` grid for the 6 curated stories with dynamic read-time badges.

**Acceptance criteria:**
- [ ] Opening `/` immediately shows the masthead, tabs, Reading Mode bar, and 6 story cards (no blocking modal)
- [ ] Clicking tabs filters cards accurately; changing Length updates read-time badges (`1 min`, `3–5 min`, `7–10 min`)
- [ ] All controls meet WCAG 2.2 AA contrast in both Light and Dark modes and have visible `focus-visible` outlines

**Verification:**
- [ ] Build succeeds: `npm run build`
- [ ] Tests pass: `npm test` covers tab filtering and read-time badge updates

**Dependencies:** Task 2, Task 5

**Files likely touched:**
- `frontend/src/components/ui/Primitives.tsx`
- `frontend/src/components/Header.tsx`
- `frontend/src/components/StoryCard.tsx`
- `frontend/src/components/HomeFeed.tsx`
- `frontend/src/App.tsx`

**Estimated scope:** Medium (5 files)

---

## Checkpoint 3: Homepage & Dual-Theme UI Verified
- [ ] `npm run build` and `npm test` pass
- [ ] Homepage renders all 6 stories with working tabs, Reading Mode bar, and Light/Dark mode toggle

---

## Task 7: Article Detail Page, Live `Tone × Length` Adaptation & Inline Article Q&A

**Description:** Implement `ArticleView` (headline, metadata, inline live `Tone × Length` switcher, client-side summary cache + fallback warning badge, rendered prose/bullets) and reusable `ChatPanel` at the bottom of the article featuring 3–4 clickable starter question chips, SSE token streaming, active-tone adaptation, and a collapsed-by-default `"Sources"` toggle for Grounding citations.

**Acceptance criteria:**
- [ ] Clicking a `StoryCard` opens the article view and displays the summary matching active `Tone × Length`
- [ ] Switching Tone or Length on the article page fetches/caches the adapted summary (showing a loading skeleton while fetching and a warning notice if fallback triggers)
- [ ] Submitting a starter chip or custom question streams the AI response smoothly and renders citations inside a collapsible `"Sources"` toggle

**Verification:**
- [ ] Build succeeds: `npm run build`
- [ ] Tests pass: `npm test` verifies `ChatPanel` starter chips and collapsible `"Sources"` toggle behavior

**Dependencies:** Task 3, Task 4, Task 6

**Files likely touched:**
- `frontend/src/components/ArticleView.tsx`
- `frontend/src/components/ChatPanel.tsx`
- `frontend/src/App.tsx`
- `frontend/src/components/__tests__/ChatPanel.test.tsx`

**Estimated scope:** Medium (4 files)

---

## Task 8: Persistent Slide-Over News Assistant Drawer ("Today's Briefing") & End-to-End Verification

**Description:** Implement `NewsAssistantDrawer` accessible from the header across both homepage and article views. Opens with a conversational `"Today's Briefing"` across all 6 stories in the user's active Tone, supports cross-story & breaking-news SSE chat with collapsible `"Sources"`, and handles `Escape` key closing & focus management. Run full verification across backend and frontend.

**Acceptance criteria:**
- [ ] `"Ask News Assistant"` opens the drawer from any view; `Escape` and close button dismiss it cleanly
- [ ] Opening the drawer displays a tone-matched `"Today's Briefing"` overview + quick briefing starter prompts
- [ ] Cross-story questions stream grounded answers over SSE with collapsible `"Sources"` links

**Verification:**
- [ ] Backend tests pass: `backend\.venv\Scripts\pytest -v`
- [ ] Frontend tests & build pass: `npm test`, `npm run lint`, `npm run build`
- [ ] End-to-end check against running FastAPI + Vite dev servers (with live Gemini API if `.env` configured)

**Dependencies:** Task 7

**Files likely touched:**
- `frontend/src/components/NewsAssistantDrawer.tsx`
- `frontend/src/components/Header.tsx`
- `frontend/src/App.tsx`

**Estimated scope:** Small-Medium (3 files)

---

## Checkpoint 4: MVP Complete
- [x] All backend & frontend unit tests, linter, and production build pass (`11` backend tests, `2` frontend tests, `eslint`, `tsc -b && vite build`)
- [x] Core V1 requirements implemented in `backend/` and `frontend/`
- [x] `GEMINI_API_KEY` configured in `backend/.env` and live Vite `/api` proxy + FastAPI + Gemini API endpoints verified (`/api/health`, `/api/articles`, `/summarize`, `/articles/{slug}/chat`, `/assistant/chat`)
