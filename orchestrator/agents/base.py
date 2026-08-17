from abc import ABC, abstractmethod


class Agent(ABC):
    """Every agent — Gmail, Stocks, Files & Projects, etc. — implements this
    interface. New agents register themselves; the orchestrator never needs
    per-agent branching logic."""

    name: str
    keywords: list[str] = []

    @abstractmethod
    def handle(self, text: str) -> dict:
        """Handle a routed request and return a JSON-serializable result.
        Convention: {"agent": self.name, "reply": str, ...extra fields}"""
        raise NotImplementedError

    def matches(self, text: str) -> bool:
        """Cheap keyword fallback used when the local LLM router is
        unavailable or unsure."""
        lowered = text.lower()
        return any(kw in lowered for kw in self.keywords)
