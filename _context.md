# Jarvis Multi-Agent App

Standalone software project (portfolio piece for the SpaceX SWE application),
living under this Jarvis workspace but architecturally separate from the
file-based assistant in `data/` — it's a real multi-language codebase, not a
CLAUDE.md-governed workflow.

## Goal

One orchestrator routes requests — from a dashboard, a laptop mic, or (later)
Alexa — to 12 single-purpose agents, each in the language that fits its job.

## Scope decisions

- **Local LLM for the orchestrator only.** Intent routing and general chat run
  against a local model via Ollama (user has an RTX 5070 — an 8B–14B quantized
  model runs comfortably). Agents that need stronger reasoning (job app
  tailoring, quiz generation) still call a cloud API. Full rationale: see the
  published plan artifact from the planning conversation.
- **Alexa + AWS IoT home automation is deferred.** Not started — user wants to
  think through the smart-plug/device side before building it. Everything
  else in the roster is in scope now.
- **canvas-study-helper and ai-job-automation are wrapped, not rewritten.**
  The Canvas Study and Job Application agents call into
  `github.com/AniYellapragada/canvas-study-helper` and the private
  `ai-job-automation` repo as external services.

## Agent roster (12)

Gmail, Calendar, Stocks, News, Education/LeetCode, Canvas Study, Job
Application, Games, Files & Projects, Home Automation (deferred), System
Control, General Knowledge.

## Layout

```
orchestrator/          Python (FastAPI) — registry, auth, local LLM router, dispatch
agents/                Python agent implementations (Gmail, Calendar, News, Education, Stocks, General Knowledge)
systems/system-control/  C# — local OS actions
systems/files-projects/  Go — filesystem watcher
systems/games/           C# stub — Steam/local game scan
integrations/          Wrappers around canvas-study-helper and ai-job-automation
dashboard/              Vite + React + TS — matches the reference JARVIS UI (dark, voice-orb centered)
```
