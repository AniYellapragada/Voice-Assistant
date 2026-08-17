# Job Application integration

`agents/job_application_agent.py` calls `ai-job-automation` directly via
subprocess — that repo is a long-running CLI script (`main.py`, driving real
Hyperbrowser browser sessions for minutes at a time), not an HTTP service, so
this isn't the same adapter pattern used for canvas-study-helper.

## Status vs. triggering a real run

- Any request **not** matching one of the trigger phrases (`"start job
  search"`, `"run job search"`, `"find me jobs"`, `"search for jobs"`) just
  reads `data/jobs.json` from the repo and reports a status summary — free,
  instant, no browser sessions spun up.
- A matching trigger phrase launches `venv\Scripts\python.exe main.py` with
  `WORKFLOW_MODE=search` in the background and returns immediately with a
  "started" message. This costs real Hyperbrowser session time — don't wire
  this to anything that could fire it accidentally (e.g. a scheduled job).

## Setup still required

1. `JOB_AUTOMATION_DIR` env var (defaults to
   `C:\Users\aniru\ai-job-automation\ai-job-automation`) must point at the
   cloned repo.
2. That repo needs its own `.env` with a **Hyperbrowser API key** —
   **do not reuse the key from `.env.example`**, it was found committed to
   the repo's git history and is treated as exposed; rotate it at
   hyperbrowser.ai first.
3. `user/Resume.pdf`, `user/job_preferences.json`, and
   `user/personal_info.json` — already present in that repo as of this
   integration.
