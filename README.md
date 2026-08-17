# Jarvis

A multi-agent personal AI assistant. A local orchestrator routes voice or
text requests to specialized agents, each backed by whichever language and
LLM actually fits the job — with a deliberate architecture controlling which
data goes to a local model and which is allowed to reach a cloud API, based
on how private it is.

## What it does

- **Talk to it by voice or text** — laptop mic → local Whisper transcription
  → agent response spoken back via a local TTS voice. No cloud speech API
  involved.
- **Manages real accounts** — reads/summarizes Gmail, checks your Calendar,
  searches and saves to Drive, all via OAuth with the narrowest scopes that
  do the job.
- **Tracks stocks** — real live prices (Yahoo Finance) for your personal
  watchlist, combined with general market news, synthesized so your specific
  holdings never leave the machine.
- **Researches topics** — pulls from arXiv papers, YouTube video transcripts,
  and web search, then synthesizes a cited, cross-referenced answer.
- **Runs your job search** — wraps a browser-automation job bot: status
  checks, triggering real searches, and finding patterns across found
  listings (salary clustering, recurring requirements, best-fit ranking).
- **Controls your computer** — opens any installed app (indexes your Start
  Menu, not a hardcoded list), runs shell commands, takes screenshots with
  local OCR, opens a specific YouTube video by title — but **nothing
  executes without your explicit approval first**. Every action is staged
  and shown to you before it runs.
- **Chains agents together** — a workflow engine supports running agents in
  parallel (e.g. a morning briefing that fans out to Stocks + News +
  Calendar at once), in sequence, in a loop, or conditionally.
- **Dashboard** — a sectioned web UI (not just a chat box) with live data:
  ticker sparklines from real price history, a job-listings table, an
  agent-network diagram, per-category views for every agent.

## Architecture

```
dashboard/          React + TypeScript — sectioned web UI
orchestrator/        Python (FastAPI) — agent registry, auth, workflow engine, local/cloud LLM routing
systems/
  system-control/    C# — OS control (launch apps, shell exec, screenshots), approval-gated
  games/             C# — installed game detection (Steam + Xbox)
  files-projects/    Go — background watcher for stale project directories
integrations/         Notes on wrapping external repos (canvas-study-helper, ai-job-automation)
```

### Privacy split

Every agent's reasoning runs on one of two models, chosen by how sensitive
the data is — never mixed:

| Stays local (Ollama) | Goes to the cloud (Gemini) |
|---|---|
| Gmail, Calendar, Drive, Stocks (your holdings), Files & Projects | General Knowledge, News, Education, job-market synthesis |

Where a private agent needs public context (e.g. Stocks needs general market
news), the public part is fetched separately and only combined with private
data on-device — the cloud model never sees your holdings, even indirectly.

### Approval gating

Nothing under System Control — launching an app, running a shell command,
taking a screenshot — executes automatically. Every request is staged, shown
to you with the exact action described, and only runs after you explicitly
approve it from the dashboard.

## Agent roster

| Agent | What it does |
|---|---|
| Gmail | Reads and summarizes unread mail (OAuth, local model) |
| Calendar | Today's events (OAuth, local model) |
| Drive | Search your Drive; save files via a scope that can only touch what Jarvis itself creates |
| Stocks | Real prices + market news, synthesized locally |
| News | Headlines, plus a multi-query trend-research mode |
| Education | Daily LeetCode challenge, plus a research mode (arXiv + YouTube transcripts + web) |
| Job Application | Wraps a browser-automation job bot — status, triggering searches, pattern synthesis |
| Canvas Study | Wraps a Canvas LMS course-sync tool |
| System Control | Open any installed app, run shell commands, screenshots + local OCR, open a specific YouTube video — all approval-gated |
| Games | Detects installed Steam and Xbox games |
| Files & Projects | Flags stale project directories |
| General Knowledge | Catch-all for anything else |

## Tech stack

| Language | Used for | Why |
|---|---|---|
| Python | Orchestrator, most agents | Fast iteration, rich API ecosystem |
| C# | System Control, Games | Native Windows interop (P/Invoke, GDI+) |
| Go | Files & Projects | Lightweight always-on watcher |
| TypeScript / React | Dashboard | Component UI, live data views |
| SQLite | Auth | Local-first credential storage |

## Setup

### 1. Local LLM (Ollama)

```
ollama pull qwen3:14b
ollama serve
```

### 2. Orchestrator

```
cd orchestrator
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
```

Create `orchestrator/.env.local` with:

```
JARVIS_JWT_SECRET=<random hex string>
GEMINI_API_KEY=<Google AI Studio key>
YOUTUBE_API_KEY=<Google Cloud API key, YouTube Data API v3 enabled>
EXA_API_KEY=<exa.ai key>
```

Then:

```
uvicorn main:app --reload
```

Runs on `http://localhost:8000`. First visit to the dashboard creates your
account — no separate setup script needed.

### 3. Dashboard

```
cd dashboard
npm install
npm run dev
```

Runs on `http://localhost:5173`.

### 4. Native agents (optional)

```
cd systems/system-control && dotnet run   # localhost:5100
cd systems/games && dotnet run            # localhost:5101
cd systems/files-projects && go run . -watch <path>   # localhost:5102
```

### 5. Google OAuth (for Gmail/Calendar/Drive)

Download an OAuth client JSON (Desktop app type) from Google Cloud Console
into `orchestrator/credentials/google_client_secret.json`, then run:

```
python scripts/google_auth_setup.py
```

once to grant access via your browser.

## What's deferred

- **Home automation (Alexa/AWS IoT)** — not started; the smart-device side
  needs more thought before building it.
- **Canvas Study** — needs one route added to the companion
  `canvas-study-helper` repo before it's live.
- **Maps** — planned for plotting job listing locations, not yet built.
