# Canvas Study integration

`orchestrator/agents/canvas_study_agent.py` POSTs to
`canvas-study-helper`'s app at `CANVAS_STUDY_URL` (default
`http://localhost:3001`), hitting a route `/api/jarvis-query` that doesn't
exist in that repo yet.

## To wire this up for real

1. Clone `github.com/AniYellapragada/canvas-study-helper` alongside this repo
   and run it (`npm run dev`) — it already has Canvas sync, quiz generation,
   and the Gemini-backed chat helper.
2. Add one route to that Next.js app: `POST /api/jarvis-query`, body
   `{ "query": string }`, response `{ "reply": string }`. It can call the
   same logic the existing AI Chat Helper feature uses — this is a thin
   adapter, not new functionality.
3. Point `CANVAS_STUDY_URL` at wherever that app runs if not the default port.

No orchestrator-side changes needed beyond that — `canvas_study_agent.py`
already degrades to a clear "not running" message if the app isn't up.
