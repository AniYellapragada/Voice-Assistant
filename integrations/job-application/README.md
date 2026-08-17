# Job Application integration

`orchestrator/agents/job_application_agent.py` is a placeholder wrapper —
`ai-job-automation` is private, so its actual API surface is unknown. It
assumes the same adapter pattern as canvas-study-helper: a local service on
`JOB_AUTOMATION_URL` (default `http://localhost:3002`) exposing
`POST /api/jarvis-query` → `{ "reply": string }`.

## To wire this up for real

1. Share the repo (or its README/API routes) so this wrapper can be adjusted
   to its actual language and endpoints instead of guessing.
2. Per your description, it should handle: tailoring a resume/cover letter to
   a job description, submitting the application, searching job boards, and
   keeping LinkedIn in sync. If those already exist as callable
   functions/scripts rather than an HTTP service, `job_application_agent.py`
   should call them directly (subprocess or Python import) instead of over
   HTTP — simpler once we know the real shape of the repo.
3. Point `JOB_AUTOMATION_URL` (or rewrite the agent) once the real interface
   is known.
