import json
import os
import subprocess
from pathlib import Path

from agents.base import Agent
from gemini import GeminiLLM

# ai-job-automation is a long-running CLI script (main.py), not an HTTP
# service — it drives real (paid) Hyperbrowser browser sessions for minutes
# at a time, so this agent shells out to it rather than making an HTTP call.
JOB_AUTOMATION_DIR = Path(
    os.environ.get("JOB_AUTOMATION_DIR", r"C:\Users\aniru\ai-job-automation\ai-job-automation")
)
JOBS_JSON = JOB_AUTOMATION_DIR / "data" / "jobs.json"
VENV_PYTHON = JOB_AUTOMATION_DIR / "venv" / "Scripts" / "python.exe"

# Only these phrases actually launch a real run — everything else is treated
# as a status check. Running the bot costs real Hyperbrowser session time and
# takes several minutes, so it should never fire on an ambiguous request.
TRIGGER_WORDS = ["start job search", "run job search", "find me jobs", "search for jobs"]

SYNTHESIZE_TRIGGERS = ["synthesize", "patterns", "insights", "what am i seeing", "summarize my search"]

# Adapted from the "Feedback Synthesizer" persona in Anas-Khan93/ai-agency-agents
# — that version assumes real product-analytics data (NPS/CSAT scores, support
# tickets, app store reviews) Jarvis has no access to. What's actually available
# here is the jobs.json list itself (public job postings, not personal/private
# data), so this keeps the "thematic pattern analysis across entries" idea and
# drops everything that assumed data sources that don't exist in this context.
SYNTHESIZE_SYSTEM_PROMPT = (
    "You are analyzing a list of job postings someone is considering. Identify "
    "patterns across them: recurring required skills, salary range trends, "
    "company/industry clusters, and which listings look like the strongest fit "
    "based on how often their requirements repeat elsewhere in the list. End "
    "with one concrete recommendation. Be concise — 4-6 sentences."
)


class JobApplicationAgent(Agent):
    name = "job_application"
    keywords = ["apply", "cover letter", "resume", "job search", "linkedin", "job"]

    def __init__(self, cloud_llm: GeminiLLM):
        self._cloud_llm = cloud_llm
        self._process: subprocess.Popen | None = None

    def _synthesize_patterns(self) -> str:
        if not JOBS_JSON.exists():
            return "No job data yet — the automation hasn't been run."
        jobs = json.loads(JOBS_JSON.read_text())
        if not jobs:
            return "No jobs tracked yet, so there's nothing to find patterns in."
        listing_lines = "\n".join(
            f"- {j.get('job_title')} at {j.get('company')} ({j.get('location')}), "
            f"{j.get('salary_range', 'salary not listed')}, status: {j.get('status')}"
            for j in jobs
        )
        return self._cloud_llm.generate(listing_lines, system=SYNTHESIZE_SYSTEM_PROMPT)

    def _status_summary(self) -> str:
        if not JOBS_JSON.exists():
            return "No job data yet — the automation hasn't been run."
        jobs = json.loads(JOBS_JSON.read_text())
        if not jobs:
            return (
                'No jobs found yet. Say "start job search" to run a real search '
                "(uses paid Hyperbrowser browser sessions, takes several minutes)."
            )
        by_status: dict[str, int] = {}
        for job in jobs:
            status = job.get("status", "unknown")
            by_status[status] = by_status.get(status, 0) + 1
        counts = ", ".join(f"{v} {k}" for k, v in by_status.items())
        latest = jobs[-1]
        return (
            f"{len(jobs)} jobs tracked ({counts}). "
            f"Latest: {latest.get('job_title')} at {latest.get('company')}."
        )

    def handle(self, text: str) -> dict:
        if not VENV_PYTHON.exists():
            return {
                "agent": self.name,
                "reply": f"ai-job-automation isn't set up at {JOB_AUTOMATION_DIR} — its venv is missing.",
                "status": "not_configured",
            }

        lowered = text.lower()
        if any(phrase in lowered for phrase in SYNTHESIZE_TRIGGERS):
            return {"agent": self.name, "reply": self._synthesize_patterns(), "status": "ok"}

        if any(phrase in lowered for phrase in TRIGGER_WORDS):
            if self._process is not None and self._process.poll() is None:
                return {
                    "agent": self.name,
                    "reply": "A job search is already running in the background.",
                    "status": "running",
                }
            if not (JOB_AUTOMATION_DIR / ".env").exists():
                return {
                    "agent": self.name,
                    "reply": "ai-job-automation has no .env with a Hyperbrowser API key — add one before running a real search.",
                    "status": "not_configured",
                }
            env = os.environ.copy()
            env["WORKFLOW_MODE"] = "search"
            self._process = subprocess.Popen(
                [str(VENV_PYTHON), "main.py"],
                cwd=str(JOB_AUTOMATION_DIR),
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return {
                "agent": self.name,
                "reply": (
                    "Started a job search in the background — this uses real (paid) "
                    "Hyperbrowser sessions and takes several minutes. Ask for status again shortly."
                ),
                "status": "started",
            }

        return {"agent": self.name, "reply": self._status_summary(), "status": "ok"}
