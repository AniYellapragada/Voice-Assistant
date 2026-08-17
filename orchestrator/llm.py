import os
from typing import Protocol

import httpx

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
# 14B fits fully in VRAM and stays fast — this model handles two jobs that
# both need to be quick: intent routing on every request, and the
# privacy-sensitive agents (Gmail, Calendar, Stocks) where data can't leave
# the machine. A bigger local model (e.g. qwen3.6:35b) trades latency for
# quality; only worth it if 14B's Gmail/Calendar/Stocks reasoning feels thin.
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:14b")
# How long Ollama keeps the model resident after the last request. Default is
# 5 minutes, which meant any gap between requests forced a ~60s cold reload
# of a 35B model on the next call. "30m" keeps it warm through normal usage
# gaps; use "-1" instead if you want it to never unload while Ollama runs.
OLLAMA_KEEP_ALIVE = os.environ.get("OLLAMA_KEEP_ALIVE", "30m")
# Qwen3-family models do a hidden reasoning pass by default before answering —
# measured 25.7s vs 4.7s for the same prompt with it off, no visible quality
# loss on the simple routing/summarization tasks this client handles. Off by
# default; set OLLAMA_THINK=true if a specific use case needs deeper reasoning.
OLLAMA_THINK = os.environ.get("OLLAMA_THINK", "false").lower() == "true"


class LLMClient(Protocol):
    """Structural interface shared by LocalLLM and GeminiLLM — agents and the
    registry depend on this, not on either concrete class, so routing which
    agent gets which backend is just a constructor choice in main.py."""

    def generate(self, prompt: str, system: str | None = None) -> str: ...


class LocalLLM:
    """Thin client for the local Ollama instance. Used for intent routing
    (sees every request before we know its destination) and for agents
    handling private data — Gmail, Calendar, Stocks, Files & Projects. Never
    leaves the machine."""

    def __init__(self, base_url: str = OLLAMA_URL, model: str = OLLAMA_MODEL):
        self.base_url = base_url
        self.model = model

    def generate(self, prompt: str, system: str | None = None) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": OLLAMA_KEEP_ALIVE,
            "think": OLLAMA_THINK,
        }
        if system:
            payload["system"] = system
        try:
            # 120s wasn't enough under real conditions — GPU contention from
            # something else running (a game, another app) can push even a
            # short reply well past a minute since the 36B model is mostly
            # CPU-bound whenever VRAM is squeezed. 300s gives it room to
            # finish rather than erroring out on something that's just slow.
            resp = httpx.post(f"{self.base_url}/api/generate", json=payload, timeout=300)
            resp.raise_for_status()
            return resp.json()["response"].strip()
        except httpx.HTTPError as exc:
            raise LLMUnavailable(f"Ollama unreachable at {self.base_url}: {exc}") from exc

    def classify_intent(self, text: str, agent_names: list[str]) -> str | None:
        """Ask the local model which registered agent should handle `text`.
        Falls back to None (caller should keyword-match) if the model is
        unavailable or returns something unrecognized."""
        system = (
            "You are an intent router. Given a user request and a list of agent "
            "names, reply with exactly one agent name from the list and nothing else. "
            "If none fit, reply with 'general_knowledge'."
        )
        prompt = f"Agents: {', '.join(agent_names)}\nRequest: {text}\nAgent:"
        try:
            answer = self.generate(prompt, system=system).strip().lower()
        except LLMUnavailable:
            return None
        for name in agent_names:
            if name.lower() in answer:
                return name
        return None


class LLMUnavailable(Exception):
    pass
