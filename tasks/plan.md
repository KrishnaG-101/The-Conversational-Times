# Implementation Plan: The Conversational Times — V1

Source spec: [PROJECT_SPEC.md](../PROJECT_SPEC.md)

## Overview
Build a *Shadcn/ui*-styled, editorial news web application (**Python + FastAPI** backend, **React + Vite + TypeScript** frontend) where 6 trending late-November 2026 world stories dynamically adapt across **4 Tones × 3 Lengths**, paired with **article-scoped SSE conversational Q&A** and a **persistent News Assistant drawer** powered by **Gemini 2.5 Flash** (`google-genai` SDK) with **Google Search Grounding** and collapsible `"Sources"` citations. V1 supports both **Light and Dark modes** using monochrome `shadcn` semantic tokens.

## Architecture Decisions
- **Clean Backend AI Abstraction (`LLMProvider`):** Wrap `google-genai` (`gemini-2.5-flash`) inside `GeminiProvider` implementing an `LLMProvider` protocol so unit tests can mock it cleanly and Phase 2 can swap in self-hosted **Gemma** without frontend edits.
- **Hybrid Caching & Rate-Limit Resilience:** Pre-seed `Classic Editorial + Standard` (plus `Gen Z + Quick`) summaries for all 6 stories in `backend/app/data/articles.json`, cache newly generated `Tone × Length` combinations in backend memory + frontend `localStorage`, and fall back gracefully to the nearest cached summary if Gemini errors or rate-limits.
- **Single-Origin Dev & Demo Routing:** Configure Vite proxy (`/api` -> `http://localhost:8000`) for zero-CORS development; optionally serve `frontend/dist` from FastAPI if built for single-port demoing.
- **Monochrome `shadcn` Dual-Theme System:** CSS custom properties in `frontend/src/index.css` (`:root` for crisp `#FFFFFF` / `#111827` / `#000000` light mode and `.dark` for `#0A0A0A` / `#F9FAFB` / `#FFFFFF` dark mode), `Geist` + `Fira Code` fonts, `4/8/12/16/24/32` spacing scale, and WCAG 2.2 AA `focus-visible` states.

## Curated Starter Stories (Late November 2026)
1. **`Tech & AI` (Lead):** *NVIDIA's Historic CEO Whiplash: Jensen Huang Reinstated After Board Drama, Triggering Record $952B Surge*
2. **`Tech & AI`:** *Meta Launches Autonomous Consumer AI Agent 'Muse' Across Mobile and WhatsApp*
3. **`Markets`:** *Tech Turmoil and AI Bubble Anxieties Rattle Wall Street and Asian Indices*
4. **`Markets`:** *WTO G20 Trade Report Warns of Record Tariffs and Fragmenting Global Supply Chains*
5. **`World`:** *Strait of Hormuz Cyber and Maritime Flashpoints Strain Middle East Ceasefire*
6. **`Politics`:** *Post-Midterm GOP Foreign Policy Split and Data Center Backlash Reshape 2028 Positioning*

## Dependency Graph
```text
Repo Hygiene (.gitignore) + Backend Models & Seed Data (6 stories)
    │
    ├── LLMProvider (GeminiProvider + Google Search Grounding + Cache)
    │       │
    │       ├── Articles & Summarize API + Tests ──┐
    │       │                                      ├── Frontend Foundation (Vite + Shadcn Light/Dark + Types + API)
    │       └── Chat & Assistant SSE API + Tests ──┤       │
    │                                              │       ├── Editorial Homepage (Tabs, Reading Mode Bar, Story Cards)
    │                                              │       ├── Article Page + Live Tone×Length + Inline Article Q&A
    │                                              │       └── Persistent News Assistant Drawer ("Today's Briefing")
```

## Task List

### Phase 1: Foundation & Backend Core
- [ ] Task 1: Workspace hygiene & FastAPI project scaffold (`backend/`, `.gitignore`, `config.py`, `models.py`, `/api/health`)
- [ ] Task 2: Curate 6 trending November 2026 stories & pre-seeded summaries (`backend/app/data/articles.json`) + `GET /api/articles` & `GET /api/articles/{slug}`
- [ ] Task 3: Backend `LLMProvider` (`GeminiProvider`), prompt builders, cache & `POST /api/articles/{slug}/summarize` + `pytest` unit suite

### Checkpoint 1: Backend Core Verified
- [ ] `pytest -v` passes all article, cache, and summarize tests with mocked `LLMProvider`

### Phase 2: Conversational Streaming Endpoints (Backend)
- [ ] Task 4: SSE Streaming endpoints for Article Q&A (`/api/articles/{slug}/chat`) & News Assistant (`/api/assistant/chat`) with Google Search Grounding + collapsible sources payload + `pytest` coverage

### Checkpoint 2: Full Backend API Verified
- [ ] All backend `pytest -v` tests pass (articles, summarize, cache fallback, SSE chat + sources)

### Phase 3: Frontend Foundation & Editorial Homepage (`shadcn` Light + Dark)
- [ ] Task 5: React + Vite + TypeScript + Tailwind + `shadcn` Light/Dark design tokens (`Geist`, `Fira Code`, theme toggle, `PreferencesContext`, API/SSE client)
- [ ] Task 6: Editorial Masthead, Category/Briefing Tabs, Reading Mode Bar & 6 Story Cards (`Header`, `StoryCard`, homepage feed)

### Checkpoint 3: Homepage & Theme Verified
- [ ] `npm run build` succeeds; Light/Dark toggle, tabs, and Reading Mode persistence verified

### Phase 4: Article Reader, Inline Q&A & News Assistant Drawer
- [ ] Task 7: Article Detail View with live `Tone × Length` switching + Inline Article Q&A (`ChatPanel` with starter chips, SSE streaming, collapsible `"Sources"` toggle)
- [ ] Task 8: Persistent Slide-Over News Assistant Drawer (`"Today's Briefing"` + cross-story grounded SSE chat, keyboard `Escape`/focus handling) + frontend component tests

### Checkpoint 4: End-to-End MVP Complete
- [ ] `backend\.venv\Scripts\pytest -v`, `frontend` `npm test`, `npm run lint`, and `npm run build` all pass
- [ ] Live server + Gemini API smoke verification across homepage, article switching, Article Q&A, and News Assistant drawer

## Risks and Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| Gemini free-tier 429 rate limit during demo | Medium | Hybrid pre-seeded defaults + in-memory & `localStorage` caching + graceful fallback to nearest cached summary with `--warning` badge |
| Google Search Grounding metadata shape differences across `google-genai` versions | Medium | Defensive extraction helper in `GeminiProvider` with unit tests covering grounding chunk edge cases |
| SSE buffering or chunk split across lines in browser `fetch` | Medium | Line-buffered SSE parser in `frontend/src/lib/api.ts` handling partial `\n\n` frames cleanly |
| `GEMINI_API_KEY` missing during local testing | High | Clear `/api/health` readiness flag, `.env.example`, and non-crashing UI notice when key is absent |
