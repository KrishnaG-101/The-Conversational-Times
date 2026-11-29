# Spec: The Conversational Times — V1 (Hack Days MVP)

> **Working Title:** The Conversational Times (working name; customizable)  
> **Context:** Hack Days Hackathon (2-hour build window)  
> **Primary Requirement:** Meaningful, reliable usage of the **Gemini API** in an editorial news experience inspired by *The Times* and *The New York Times*.  
> **Workflow Status:** Phase 4 Complete — Automated tests, build, and live Gemini API / Vite proxy verified  
> **Document Purpose:** Single source of truth containing the complete V1 Specification, `shadcn` Design System integration, and the `/grill-me` Q&A Decision Log.

---

## 0. Assumptions (`ASSUMPTIONS I'M MAKING`)

1. **Web Application Target:** Modern desktop & mobile browsers only (Chrome/Edge/Firefox/Safari; no IE11).
2. **Runtime Environment:** Local Windows dev environment running **Python 3.14.0** and **Node.js v24.13.0** (`npm 11.6.2`).
3. **API Key Availability:** A valid `GEMINI_API_KEY` will be placed in `backend/.env` (never committed to git) for live summary generation, Article Q&A, and News Assistant streaming.
4. **Single-Capability Scope (Phase 0 Skipped):** Because this 2-hour hackathon MVP is one cohesive full-stack web app with shared data models (`Article`, `ReadingPreference`), we keep a single unified V1 spec (`PROJECT_SPEC.md`) instead of splitting into multiple `spec/SPEC-*.md` files.
5. **Design System:** UI components follow the **`shadcn` Design Skill** (monochrome `#000000` / `#FFFFFF` / `#111827`, `Geist` + `Fira Code`, Tailwind CSS utility tokens, WCAG 2.2 AA).
6. **Clean Deployment Separation:** `.agents/` stays strictly outside `backend/` and `frontend/` build outputs and is ignored/excluded from live project deployments.

---

## 1. Executive Summary & Core Concept

Traditional news sites publish one static article per story, forcing every reader (whether a Gen Z browser or a classic long-form reader) through the exact same prose and forcing them to leave the site to Google follow-up context (market impact, timelines, background).

**The Conversational Times** replaces static one-size-fits-all articles with an **AI-native editorial platform**:
1. **Familiar Editorial Front Page:** NYT-style navigation tabs and curated story cards.
2. **Adaptive Reading Modes:** Every story dynamically adapts across two axes—**Tone/Persona** and **Length**—saved globally and switchable live on any article.
3. **Article-Scoped Conversational Q&A:** At the bottom of every article, readers can ask follow-up questions directly (with **Gemini Google Search Grounding** for live external facts like stock impact or event timelines) in their chosen persona.
4. **Persistent News Assistant / Feeder:** A slide-over / side-rail assistant available across all pages that greets users with a conversational *"Today's Briefing"* and answers cross-story or breaking-news questions.

---

## 2. Scope: 2-Hour Hackathon MVP vs. Phase 2

### 2.1 MVP Scope (2-Hour Hackathon Build)
- **Curated Starter Dataset:** 6 rich, recent/real-world stories seeded in structured JSON across **Tech & AI**, **Markets**, **World**, and **Politics**, with pre-seeded default summaries for instant load and demo reliability.
- **On-Demand Gemini Adaptation:** Live generation + caching for additional `Tone × Length` combinations via Gemini API.
- **Two Conversational Surfaces:** Inline Article Q&A + Persistent News Assistant Drawer, both using **Gemini API** (`gemini-2.5-flash`) with **SSE streaming** and **Google Search Grounding**.
- **Client-Side Preference Persistence:** `localStorage` for active Tone & Length (no login wall or database setup required).
- **Zero-Friction Demo Entry:** Landing directly on the editorial front page (`Classic Editorial` + `Standard` default) with a prominent Reading Mode bar.

### 2.2 Phase 2 / Post-MVP Roadmap
- **Automated Live News Ingestion:** Server-side scheduled or webhook fetcher pulling from a free live news API (e.g., GNews / NewsAPI / RSS / Summly-style feed) and normalizing articles into a database.
- **Server-Side Summary Caching in DB:** Storing standardized article source text and caching generated `Tone × Length` summaries in the database (generated server-side so API keys stay protected and summaries are reused across users rather than regenerated per client).
- **Hybrid DB + Grounding Q&A:** Passing DB-stored article context as primary prompt grounding to the LLM first, invoking web/search grounding only for external/newer follow-up questions.
- **Self-Hosted Open-Source LLM Option (Gemma):** Replacing or supplementing the Gemini API behind a clean backend LLM provider interface with a self-hosted open-weights model (such as **Gemma** via Ollama / vLLM) on the application server to eliminate per-token API costs in production. (For the hackathon MVP, Gemini API is required and used exclusively.)
- **User Accounts & Auth:** Persistent user profiles, saved preferences, reading history, and bookmarks.

---

## 3. Target User Experience & Functional Requirements

### 3.1 Homepage & Navigation
- **Immediate Landing State:** Users land directly on the editorial front page (no blocking onboarding modal) with default Reading Mode set to **`Classic Editorial` + `Standard`**.
- **Top Navigation Tabs (NYT-style):**
  - `Top Stories`
  - `For You / Daily Briefing`
  - `Tech & AI`
  - `Markets`
  - `World`
  - `Politics`
- **Global Header Controls:**
  - **Reading Mode Pill / Bar:** Prominent live selector for **Tone** and **Length**, plus an optional **"Personalize"** quick-popover.
  - **"Ask News Assistant" Trigger:** Opens the persistent slide-over / side-rail News Assistant drawer from any page.
- **Story Cards (6 Curated Stories):**
  Each card displays:
  - Category badge (e.g., `Tech & AI`, `Markets`)
  - Headline
  - Short 1–2 line editorial hook
  - Dynamic Read-Time badge reflecting the currently selected Length (`1 min`, `3–5 min`, `7–10 min`)
  - Relative timestamp / published date
  - Optional editorial visual / placeholder (exact visual treatment deferred to the Design Skill)

### 3.2 Two-Axis Reading Preference Engine
Preferences persist globally (`localStorage`) and can be toggled live on the homepage or inside any article page.

#### Axis 1: Tone / Persona (4 Options)
1. **`Classic Editorial`** — Formal, balanced, authoritative *NYT / The Times* journalism prose.
2. **`Gen Z`** — Punchy, conversational, relatable, zero-fluff framing without losing factual accuracy.
3. **`Executive Brief`** — Crisp, structured, business/market/strategic takeaways and bulleted impact.
4. **`ELI5`** — Plain-English explanations using clear, intuitive analogies for non-specialists.

#### Axis 2: Summary Length (3 Options)
1. **`Quick`** — **1 minute** read (`~120–240 words`)
2. **`Standard`** — **3 to 5 minutes** read (`~350–600 words`)
3. **`Deep Dive`** — **7 to 10 minutes** read (`700+ words`)

### 3.3 Article Page & Inline Conversational Q&A
- **Header & Controls:** Story category, headline, timestamp, dynamic read-time badge, and inline **Tone × Length** switcher so users/judges can transform the article live.
- **Adaptive Article Body:** Renders the pre-seeded summary (if matching default/cached) or streams/fetches the requested `Tone × Length` summary from FastAPI + Gemini, caching the result so switching back is instant.
- **Inline Article Q&A (Bottom of Article):**
  - Scoped to the current story (seeded article facts + Gemini Google Search Grounding for external follow-ups such as stock impact, reactions, or timelines).
  - **Persona Alignment:** AI answers adapt to the user's active **Tone/Persona**.
  - **Starter Question Chips:** Displays **3–4 story-specific clickable chips** (e.g., *"What was the stock market impact?"*, *"Key timeline of events"*, *"Why does this matter long-term?"*) plus a free-form chat input.
  - **Collapsible Citations:** Any Google Search grounding links are tucked inside a clean, collapsible **`"Sources"`** toggle beneath each AI response.

### 3.4 Persistent News Assistant / Feeder Drawer
- **Access:** Slide-over drawer (or side-rail on wide screens) accessible from the header on both the homepage and every article page.
- **Initial Greeting:** Automatically opens with a conversational **"Today's Briefing"** summarizing key highlights across the 6 curated stories in the user's active **Tone/Persona**.
- **Capabilities:** Answers cross-story comparisons, "catch me up on Tech today", and live breaking-news queries using **Gemini Google Search Grounding** + collapsible **`"Sources"`** toggle.

---

## 4. Technical Architecture & API Specification

### 4.1 Tech Stack
- **Backend:** Python + **FastAPI**
  - Official `google-genai` Python SDK wrapped behind a clean `LLMProvider` service layer (uses `GeminiProvider` for the hackathon MVP; easily swappable to a self-hosted `GemmaProvider` in Phase 2 without frontend changes)
  - Primary Model: `gemini-2.5-flash` (fast, supports streaming + Google Search grounding tool)
  - Environment config via `.env` (`GEMINI_API_KEY`) — never exposed to browser
  - Server-Sent Events (SSE) for streaming summaries and chat responses
- **Frontend:** **React + Vite**
  - Vite dev server proxy routing `/api/*` -> `http://localhost:8000` (avoids CORS complexity during local dev)
  - Production / demo option: FastAPI can serve the built `frontend/dist` static bundle on a single port
  - Styling & visual design system to be supplied via external **Design Skill**
  - Implementation workflow/conventions to be guided via external **Software Development Framework Skill**

### 4.2 Hybrid Caching & Free-Tier Reliability Strategy
- **Seed Data (`backend/data/articles.json`):** Contains the 6 curated stories with rich base facts/source notes, starter question chips, and pre-seeded summaries for the default `Classic Editorial + Standard` (and optionally `Gen Z + Quick`) views.
- **Server + Client Cache:** Newly generated `Tone × Length` summaries are cached in memory on FastAPI (and in `localStorage` / React state on the client) keyed by `(article_slug, tone, length)` to minimize API calls and prevent 429 rate limits during live demos.
- **Graceful Fallback:** If Gemini fails or hits rate limits during a summary switch, return the nearest cached/seeded summary with a non-intrusive notice rather than breaking the page.

### 4.3 Planned Backend API Endpoints
| Method & Path | Purpose | Response Mode |
| :--- | :--- | :--- |
| `GET /api/health` | Health check + API key/model readiness status | JSON |
| `GET /api/articles` | List all 6 curated stories (with optional `?category=` filter) | JSON |
| `GET /api/articles/{slug}` | Get full story metadata, starter questions, and pre-seeded summaries | JSON |
| `POST /api/articles/{slug}/summarize` | Generate (or return cached) summary for `{ tone, length }` | SSE stream or JSON |
| `POST /api/articles/{slug}/chat` | Article-scoped Q&A (`{ messages, tone }`) with Google Search grounding + sources | SSE stream |
| `POST /api/assistant/chat` | Global News Assistant (`{ messages, tone }`) across all stories + Google Search grounding | SSE stream |

### 4.4 Core Data Models (Logical Schema)
- **`Article`:** `id`, `slug`, `category`, `headline`, `hook`, `published_at`, `source_context`, `image_url` (optional), `starter_questions: string[]`, `cached_summaries: Record<string, string>` (keyed by `"${tone}:${length}"`)
- **`ReadingPreference`:** `tone` (`classic_editorial` | `gen_z` | `executive_brief` | `eli5`), `length` (`quick` | `standard` | `deep_dive`)
- **`ChatMessage`:** `role` (`user` | `assistant`), `content`, `sources?: { title: string, url: string }[]`

---

## 5. Design System Specification (`shadcn` Skill Integration)

Restatement of design intent: Deliver a crisp, monochrome, high-contrast *Shadcn/ui*-inspired editorial reading and conversational interface that prioritizes typography, visual hierarchy, keyboard accessibility, and clean component states.

### 5.1 Design Tokens & Foundations (Light & Dark Modes)
- **Theme Support:** Supports both **Light** and **Dark** modes via CSS variables (`.dark` class on `<html>` persisted in `localStorage`, defaulting to light crisp editorial or system preference, with a header theme toggle).
- **Light Mode Color Palette (Semantic Tokens):**
  - `--primary`: `#000000` (primary buttons, active nav/tab indicators, key accents)
  - `--secondary`: `#111111` (secondary high-contrast actions/surfaces)
  - `--surface`: `#FFFFFF` (page canvas, card backgrounds, drawers)
  - `--surface-elevated`: `#F9FAFB` (subtle muted panels, chat bubbles)
  - `--text`: `#111827` (primary body & headings)
  - `--text-muted`: `#4B5563` (WCAG 2.2 AA compliant metadata/hooks)
  - `--border`: `#E5E7EB` (crisp editorial hairlines)
- **Dark Mode Color Palette (Monochrome Shadcn Inversion):**
  - `--primary`: `#FFFFFF` (primary buttons, active indicators)
  - `--secondary`: `#E5E7EB` (secondary accents)
  - `--surface`: `#0A0A0A` (page canvas, drawers)
  - `--surface-elevated`: `#141414` (card surfaces, chat panels)
  - `--text`: `#F9FAFB` (primary body & headings)
  - `--text-muted`: `#9CA3AF` (WCAG 2.2 AA compliant metadata/hooks)
  - `--border`: `#262626` (subtle dark hairlines)
- **Status Tokens (Shared):**
  - `--success`: `#16A34A` (grounded/verified indicator)
  - `--warning`: `#D97706` (rate-limit/fallback notice)
  - `--danger`: `#DC2626` (error states)
- **Typography:**
  - **Primary & Display (`h1`, `body-md`):** `Geist` (`h1: 2rem`, `body-md: 1rem`)
  - **Monospace / Metadata Labels (`label-caps`):** `Fira Code` (`0.75rem`, uppercase tracking for category tags, read-time badges, timestamps)
  - **Scale & Weights:** `12 / 14 / 16 / 20 / 24 / 32` px; weights `100..900`
- **Spacing & Radii:**
  - **Spacing Scale:** `4 / 8 / 12 / 16 / 24 / 32` px
  - **Border Radius:** `sm: 4px`, `md: 8px`
- **Accessibility & Writing Tone:**
  - **WCAG 2.2 AA** contrast compliance, keyboard-first navigation (Tab/Enter/Escape for tabs, preference pills, starter chips, and News Assistant drawer), and visible `focus-visible` rings on every interactive element.
  - Explicit interaction states on all interactive components: `default`, `hover`, `focus-visible`, `active`, `disabled`, `loading` (skeleton/streaming indicator), and `error`.
  - **Prohibited Anti-Patterns:** Low-contrast gray-on-white body text, inconsistent spacing outside the `4/8/12/16/24/32` scale, ambiguous button labels, or raw hex values hardcoded inside components instead of semantic CSS/Tailwind tokens.

---

## 6. Engineering Standards (`spec-driven-development` Phase 1 Completion)

### 6.1 Commands
- **Backend Setup & Dev:**
  - `python -m venv backend\.venv`
  - `backend\.venv\Scripts\pip install -r backend\requirements.txt`
  - `backend\.venv\Scripts\uvicorn app.main:app --reload --port 8000` (run inside `backend/`)
- **Backend Tests:**
  - `backend\.venv\Scripts\pytest -v` (run inside `backend/`)
- **Frontend Setup & Dev:**
  - `npm install` (run inside `frontend/`)
  - `npm run dev` (starts Vite dev server with `/api` proxy to `http://localhost:8000`)
- **Frontend Build, Typecheck & Test:**
  - `npm run build` (`tsc -b && vite build` inside `frontend/`)
  - `npm run lint` (ESLint check inside `frontend/`)
  - `npm test` (`vitest run` inside `frontend/`)

### 6.2 Project Structure
```text
Hack-Days-Indore-Project/
├── .agents/                    # Cloned skills (never bundled into live app)
├── .gitignore                  # Excludes .env, .venv, node_modules, dist, .agents/
├── PROJECT_SPEC.md             # Master V1 Spec + Q&A Log
├── tasks/                      # Phase 2 plan (tasks/plan.md) & Phase 3 tasks (tasks/todo.md)
├── backend/
│   ├── .env.example            # GEMINI_API_KEY placeholder
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py             # FastAPI app, CORS/static serving, routers
│   │   ├── config.py           # Settings / env loading
│   │   ├── models.py           # Pydantic schemas (Article, ReadingPreference, ChatRequest)
│   │   ├── data/
│   │   │   └── articles.json   # 6 curated recent stories + pre-seeded summaries
│   │   ├── services/
│   │   │   ├── llm_provider.py # Abstract LLMProvider + GeminiProvider (swappable to Gemma later)
│   │   │   ├── prompts.py      # Tone × Length prompt builders & grounding instructions
│   │   │   └── cache.py        # In-memory summary cache + fallback lookup
│   │   └── routers/
│   │       ├── articles.py     # /api/articles & /api/articles/{slug}/summarize
│   │       └── chat.py         # /api/articles/{slug}/chat & /api/assistant/chat (SSE)
│   └── tests/
│       └── test_api.py         # FastAPI TestClient tests with mocked LLMProvider
└── frontend/
    ├── index.html              # Loads Geist & Fira Code fonts
    ├── package.json
    ├── vite.config.ts          # /api -> http://localhost:8000 proxy
    ├── src/
    │   ├── index.css           # Shadcn CSS variables & Tailwind utilities
    │   ├── types/news.ts       # Shared TypeScript interfaces
    │   ├── lib/api.ts          # REST + SSE client helpers
    │   ├── context/PreferencesContext.tsx
    │   ├── components/
    │   │   ├── ui/             # Shadcn-style primitives (Button, Badge, Card, Drawer, Tabs)
    │   │   ├── Header.tsx      # Masthead, nav tabs, Reading Mode bar, Assistant trigger
    │   │   ├── StoryCard.tsx   # Editorial card with hook, label-caps badge, read-time
    │   │   ├── ArticleView.tsx # Live Tone × Length switcher + adaptive summary + Q&A
    │   │   ├── ChatPanel.tsx   # Reusable SSE chat UI with starter chips & collapsible Sources
    │   │   └── NewsAssistantDrawer.tsx
    │   └── App.tsx
```

### 6.3 Code Style
- **Backend (Python / FastAPI):** Type hints everywhere, Pydantic v2 models, explicit service boundaries (`LLMProvider` protocol so `GeminiProvider` can be swapped cleanly).
```python
class LLMProvider(Protocol):
    async def generate_summary(self, article: Article, tone: Tone, length: Length) -> str: ...
    async def stream_chat(
        self, system_prompt: str, messages: list[ChatMessage], use_search: bool = True
    ) -> AsyncIterator[ChatChunk]: ...
```
- **Frontend (React / TypeScript / Shadcn):** Functional components, semantic design tokens (no raw hardcoded hex in components), strict TypeScript interfaces, explicit loading/error/focus-visible states:
```tsx
<button
  type="button"
  onClick={onSelect}
  className="rounded-[4px] border border-border bg-surface px-3 py-1.5 font-mono text-xs uppercase tracking-wider text-text transition-colors hover:bg-neutral-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary disabled:opacity-50"
>
  {label}
</button>
```

### 6.4 Testing Strategy
- **Backend (`pytest` + `fastapi.testclient.TestClient`):**
  - Test `/api/health`, `/api/articles`, category filtering, `/api/articles/{slug}`, cached summary hits, on-demand summary caching + fallback when `LLMProvider` raises an error, and SSE formatting on `/chat` + `/assistant/chat` using a **mocked `LLMProvider`** (zero live Gemini API tokens burned in unit tests).
- **Frontend (`tsc -b` + `vite build` + `vitest`):**
  - Typecheck + production bundle build must pass with 0 errors.
  - Component/unit tests for `PreferencesContext` (`localStorage` persistence) and `ChatPanel` (collapsible `"Sources"` toggle & starter chip click).
- **End-to-End Smoke Verification:**
  - Verify live FastAPI + Gemini API integration (summary generation, Article Q&A SSE stream with collapsible Google Search sources, and News Assistant `"Today's Briefing"`).

### 6.5 Boundaries
- **Always do:**
  - Keep `GEMINI_API_KEY` strictly in `backend/.env` (never in `frontend/` or git).
  - Run backend tests and frontend build after changes.
  - Preserve semantic `shadcn` design tokens and WCAG 2.2 AA focus states.
  - Cache generated summaries to protect Gemini free-tier quota.
- **Ask first:**
  - Adding a database, authentication, or heavy third-party dependencies not listed in this spec.
  - Expanding scope beyond the 6 curated stories or adding V2 features mid-hackathon.
- **Never do:**
  - Commit secrets or `.env` files.
  - Bundle `.agents/` into `frontend/dist` or production app builds.
  - Leave broken/unverified code or silence failing tests.

### 6.6 Success Criteria (Testable Acceptance Conditions for V1)
1. **Immediate Front Page Load:** Opening `/` renders the *Shadcn*-styled editorial masthead, 6 category/briefing tabs, Reading Mode bar (defaulting to `Classic Editorial` + `Standard`), and 6 curated story cards with 0 console errors.
2. **Global & Live Preference Adaptation:** Changing Tone (`Classic Editorial`, `Gen Z`, `Executive Brief`, `ELI5`) or Length (`Quick` 120–240w, `Standard` 350–600w, `Deep Dive` 700+w) updates read-time badges, persists across reloads via `localStorage`, and updates the article body on demand (returning cached results instantaneously on repeat switches).
3. **Article-Scoped Conversational Q&A:** Opening any article displays 3–4 clickable starter question chips and a chat input; submitting a question streams a tone-matched Gemini response over SSE and displays Google Search grounding links inside a collapsed-by-default `"Sources"` toggle.
4. **Persistent News Assistant Drawer:** Clicking `"Ask News Assistant"` from any view opens a keyboard-accessible slide-over drawer (`Escape` closes, focus trapped/managed) with a conversational `"Today's Briefing"` across all 6 stories and supports cross-story Q&A with collapsible `"Sources"`.
5. **Graceful API Fallback:** If Gemini fails or rate-limits on a summary request, the API/UI gracefully serves the nearest cached summary with a non-blocking warning indicator.
6. **Build & Test Pass:** `pytest -v` passes all backend unit tests (with mocked `LLMProvider`) and `npm run build` succeeds cleanly.

### 6.7 Resolved Open Questions (Approved)
1. **Starter Stories:** Curate and ground **6 real trending world news stories** across `Tech & AI`, `Markets`, `World`, and `Politics` during implementation.
2. **Light & Dark Mode:** V1 supports **both Light and Dark modes** via a header theme toggle using `shadcn` monochrome semantic tokens (`localStorage` persisted).

---

## 7. Complete `/grill-me` Q&A Decision Log

Below is the chronological record of every question asked and decision made during the specification interview.

| # | Topic | Question Asked | User Decision & Notes |
| :- | :--- | :--- | :--- |
| **Q1** | News Sourcing & Grounding | How should the 4–6 news stories and follow-up facts be sourced for the 2-hour MVP? | **Curated starter set (4–6 stories)** seeded with grounded recent news context + **Gemini Search Grounding** for live Q&A follow-ups. Summary length also tied to user preference. Long-term (Phase 2): integrate a free live news API alongside curated content. |
| **Q2** | Reading Preferences Structure | How should user reading preferences work across the site and on each article page? | **Two axes: Tone/Persona + Length**, switchable live on any article and saved globally across the site. |
| **Q3** | Gemini Caching & Free-Tier Strategy | How should tailored article summaries be generated and served within Gemini free-tier limits? | **Hybrid:** Pre-seed/cache default persona summaries for the 6 demo articles; generate other `Tone × Length` combos on demand via Gemini with client/server caching + fallback. Conversational Q&A and News Assistant use the Gemini API directly (user has credits available). |
| **Q4** | Conversational UI Surfaces | How should the Article Q&A and News Assistant/Feeder be structured in the UI? | **Two clear roles:** Inline/bottom **Article Q&A** (scoped to current story + suggested prompt chips) AND a persistent slide-over/side-rail **News Assistant** drawer accessible across all pages for cross-story & breaking news chat. |
| **Q5** | Homepage Layout & Tabs | How should the main homepage layout, navigation tabs, and story cards be organized? | **NYT-style top nav tabs** (`Top Stories`, `Tech & AI`, `Markets`, `World`, `Politics`) filtering the cards + a `For You / Daily Briefing` tab, with a header **Reading Mode pill** (Tone + Length) and **"Ask News Assistant"** trigger. |
| **Q6** | Tone & Length Presets | Which exact Tone/Persona and Length presets should be included? | **4 Tones:** `Classic Editorial`, `Gen Z`, `Executive Brief`, `ELI5`. **3 Lengths (custom word/time targets):** `Quick` (1 min, 120–240 words), `Standard` (3–5 min, 350–600 words), `Deep Dive` (7–10 min, 700+ words). |
| **Q7** | Citations & Grounding UX | How should the AI handle citations, live fact-checking, and external context in Q&A? | Enable Gemini Google Search Grounding on Q&A & News Assistant, and **show source links only inside a collapsible `"Sources"` toggle** to keep the editorial chat clean. |
| **Q8** | Technical Architecture Inquiry | What technical architecture and Gemini API setup should the SRS specify? | User asked whether **Python + FastAPI** (backend) + **React + Vite** (frontend) works for a dynamic UI vs. Next.js. Confirmed yes—FastAPI + React/Vite supports full dynamic UI, SSE streaming, and clean Python AI orchestration. |
| **Q9** | Stack Confirmation | Lock in Python + FastAPI + React/Vite and choose streaming vs. JSON? | **Confirmed:** Python + FastAPI (backend) and React + Vite (frontend), with **SSE streaming** and **Vite `/api` proxy**. |
| **Q10** | Conversational Tone & Starter Chips | Should Article Q&A and News Assistant also adapt to the active Tone, and include starter chips? | **Yes:** Both Article Q&A and News Assistant adopt the active Tone/Persona, show **3–4 story-specific starter question chips**, and open the News Assistant with a conversational **"Today's Briefing"** overview. |
| **Q11** | Story Topics & Card Fields | What should the 4–6 curated stories cover, and what should each homepage card display? | **6 curated real/recent stories** across `Tech & AI`, `Markets`, `World`, and `Politics`; each card shows Category, Headline, short hook, dynamic Read-time badge (matching selected Length), Timestamp, and optional editorial visual/placeholder—leaving exact styling to the Design Skill. |
| **Q12** | First-Time Visitor / Judge Flow | What should a first-time visitor or hackathon judge see immediately on load? | **Land straight on the editorial front page** (default: `Classic Editorial` + `Standard`) with a prominent top Reading Mode bar so judges see the news UI immediately, plus an optional `"Personalize"` quick-popover. |
| **Q13** | File Output & Phase 2 Boundaries | Where should the spec + Q&A file be saved, and confirm Auth/DB/Live News API in Phase 2? | Saved as **`PROJECT_SPEC.md`** in workspace root. Auth, DB, and Live News API ingestion remain strictly **Phase 2** (post-MVP if extra time permits). |
