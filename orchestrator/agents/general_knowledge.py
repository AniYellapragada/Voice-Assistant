from agents.base import Agent
from llm import LLMClient


class GeneralKnowledgeAgent(Agent):
    """Catch-all for anything that doesn't match one of the other 11 agents.
    Runs on Gemini (cloud) by default — nothing here is private, so it's fine
    to trade the on-device guarantee for a stronger model."""

    name = "general_knowledge"
    keywords: list[str] = []  # deliberately empty — it's the fallback

    def __init__(self, llm: LLMClient):
        self._llm = llm

    def handle(self, text: str) -> dict:
        reply = self._llm.generate(
            text, system="You are Jarvis, a concise personal assistant. Answer directly."
        )
        return {"agent": self.name, "reply": reply}
