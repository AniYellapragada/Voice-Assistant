import os

import httpx

from agents.base import Agent

# canvas-study-helper (github.com/AniYellapragada/canvas-study-helper) runs as
# its own Next.js app; this agent is a thin HTTP wrapper, not a reimplementation.
CANVAS_STUDY_URL = os.environ.get("CANVAS_STUDY_URL", "http://localhost:3001")


class CanvasStudyAgent(Agent):
    name = "canvas_study"
    keywords = ["canvas", "assignment", "quiz", "course deadline"]

    def handle(self, text: str) -> dict:
        try:
            resp = httpx.post(
                f"{CANVAS_STUDY_URL}/api/jarvis-query", json={"query": text}, timeout=15
            )
            resp.raise_for_status()
            return {"agent": self.name, "reply": resp.json().get("reply", "")}
        except httpx.HTTPError:
            return {
                "agent": self.name,
                "reply": "canvas-study-helper isn't running — start it locally on port 3001 "
                "(see projects/jarvis-app/integrations/canvas-study/README.md).",
                "status": "not_running",
            }
