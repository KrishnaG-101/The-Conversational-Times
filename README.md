# The Conversational Times

> **An AI-adaptive, conversational editorial news platform** inspired by *The Times* and *The New York Times*, built for the Hack Days hackathon.

Instead of forcing every reader through a single static article, **The Conversational Times** dynamically adapts every story across **4 Reading Tones × 3 Lengths**, pairs each story with **grounded inline Q&A**, and offers a persistent **News Assistant** drawer across the site—powered by **Gemini API** (`gemini-3.5-flash-lite`) with automatic **Groq / xAI Grok / Ollama fallback** and a live **DuckDuckGo + Google News RSS grounding tool**.

---

## Screenshots

| Editorial Front Page (Shadcn Light/Dark + Reading Mode) | Adaptive Article Reader & Inline Q&A |
| :---: | :---: |
| ![Editorial Homepage](./assets/homepage.png) | ![Article Reader & Q&A](./assets/article-qa.png) |

| Persistent News Assistant Drawer ("Today's Briefing" + Live Grounding) |
| :---: |
| ![Ask News Assistant Drawer](./assets/ask-assistant.png) |

---

## Key Features

- **Editorial Front Page & Section Tabs:** *NYT*-style navigation (`Top Stories`, `For You · Daily Briefing`, `Tech & AI`, `Markets`, `World`, `Politics`) showcasing 6 curated late-November 2026 world stories.
- **Two-Axis Reading Mode Engine (Live + Global Persistence):**
  - **4 Tones:** `Classic Editorial`, `Gen Z`, `Executive Brief`, `ELI5`
  - **3 Lengths:** `Quick` (`1 min · 120–240 words`), `Standard` (`3–5 min · 350–600 words`), `Deep Dive` (`7–10 min · 700+ words`)
  - Hybrid pre-seeded + in-memory & `localStorage` caching with graceful fallback.
- **Article-Scoped Conversational Q&A:** Story-specific starter chips, Server-Sent Events (SSE) token streaming, active-tone responses, Markdown rendering (`react-markdown` + `remark-gfm`), and clickable citations tucked inside a collapsible **`Sources`** toggle.
- **Persistent News Assistant Drawer:** Slide-over drawer accessible from any page opening with a synthesized *"Today's Briefing"* and supporting cross-story comparisons and live follow-ups.
- **Live Web & News Grounding Tool:** Concurrent **DuckDuckGo Web + Google News RSS** grounding (`backend/app/services/grounding.py`) with headline entity resolution so follow-up questions stay accurate even without paid search quota.
- **Multi-Provider Resilience:** Ordered `FallbackLLMProvider` chain (`Primary Gemini` → `Backup Gemini` → `Groq / xAI Grok / local Ollama`).
- **Shadcn Dual-Theme UI:** Monochrome Light & Dark modes (`Geist` + `Fira Code`, `4/8/12/16/24/32` spacing scale, WCAG 2.2 AA `focus-visible` states).

---

## Architecture

```text
React + Vite + TypeScript (Shadcn Light/Dark UI)
        │  /api/* (Vite dev proxy in local dev)
        ▼
Python + FastAPI
  ├── /api/articles & /summarize     → SummaryCache + LLMProvider
  ├── /api/articles/{slug}/chat      → Grounding Tool + SSE Stream
  ├── /api/assistant/chat            → Cross-Story Context + Grounding + SSE
  └── /api/tools/grounding           → DuckDuckGo Web + Google News RSS
        │
        ▼
FallbackLLMProvider Chain
  1. GeminiProvider (google-genai: gemini-3.5-flash-lite)
  2. Backup GeminiProvider (optional GEMINI_BACKUP_API_KEY)
  3. OpenAICompatibleProvider (Groq qwen/qwen3.8-27b, xAI Grok, or Ollama)
```

---

## Project Structure

```text
The-Conversational-Times/
├── assets/                     # Screenshots for README
├── backend/
│   ├── .env.example            # API key & fallback provider template
│   ├── requirements.txt
│   ├── app/
│   │   ├── config.py           # Settings & model normalization
│   │   ├── main.py             # FastAPI app & /api/health
│   │   ├── models.py           # Pydantic v2 schemas
│   │   ├── data/articles.json  # 6 curated stories + pre-seeded summaries
│   │   ├── routers/            # articles.py, chat.py
│   │   └── services/           # llm_provider.py, grounding.py, prompts.py, cache.py, store.py
│   └── tests/                  # Pytest suite (18 unit tests)
├── frontend/
│   ├── index.html              # Geist + Fira Code fonts
│   ├── vite.config.ts          # /api -> http://127.0.0.1:8000 proxy
│   └── src/
│       ├── index.css           # Shadcn Light/Dark tokens
│       ├── context/            # ThemeContext, PreferencesContext
│       ├── lib/api.ts          # REST + SSE client
│       └── components/         # Header, StoryCard, HomeFeed, ArticleView, ChatPanel, MarkdownContent, NewsAssistantDrawer
├── tasks/                      # Implementation plan (plan.md) & checklist (todo.md)
├── PROJECT_SPEC.md             # Master V1 specification & Q&A decision log
└── .gitignore                  # Excludes .env, .venv, node_modules, dist, .agents/
```

---

## Quick Start

### 1. Configure Environment Variables
Copy `backend/.env.example` to `backend/.env` and fill in your Gemini API key (and optional Groq / Grok / Ollama fallback):

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite

# Optional Backup Gemini Key
GEMINI_BACKUP_API_KEY=

# Optional OpenAI-Compatible Fallback (Groq, xAI Grok, or local Ollama)
FALLBACK_BASE_URL=https://api.groq.com/openai/v1
FALLBACK_MODEL=qwen/qwen3.8-27b
FALLBACK_API_KEY=
```

- **Local Ollama (no key required):** set `FALLBACK_BASE_URL=http://localhost:11434/v1` and `FALLBACK_MODEL=gemma3:4b`.
- **xAI Grok:** set `FALLBACK_BASE_URL=https://api.x.ai/v1` and `FALLBACK_MODEL=grok-3-mini`.

### 2. Start the FastAPI Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 3. Start the React + Vite Frontend
```powershell
cd frontend
npm install
npm run dev
```

Open **http://127.0.0.1:5173** in your browser.

---

## Verification & Testing

```powershell
# Backend unit tests (20 tests with mocked LLM & grounding transports)
cd backend
.\.venv\Scripts\pytest.exe -v

# Frontend unit tests, linter, and production build
cd frontend
npm test
npm run lint
npm run build
```

---

## Deployment (Render & Embarko)

### Render (Single Web Service via `render.yaml`)
FastAPI automatically serves the built `frontend/dist` React SPA when present:
- **Build Command:** `cd frontend && npm install && npm run build && cd ../backend && pip install -r requirements.txt`
- **Start Command:** `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/api/health`
- **Environment Variables:** `GEMINI_API_KEY`, `GEMINI_MODEL=gemini-3.5-flash-lite`, `FALLBACK_BASE_URL=https://api.groq.com/openai/v1`, `FALLBACK_MODEL=qwen/qwen3.8-27b`, `FALLBACK_API_KEY`

### Embarko (Split Frontend + Backend)
- Deploy `backend/` as a Python service (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`) with the same env vars (`*.embarko.app` CORS is already allowed).
- Deploy `frontend/` as a static site with `VITE_API_BASE_URL=https://<your-backend>.embarko.app`.
