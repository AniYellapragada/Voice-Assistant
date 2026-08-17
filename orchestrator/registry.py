from agents.base import Agent
from llm import LocalLLM


class Registry:
    def __init__(self, llm: LocalLLM):
        self._agents: dict[str, Agent] = {}
        self._llm = llm

    def register(self, agent: Agent) -> None:
        self._agents[agent.name] = agent

    def names(self) -> list[str]:
        return list(self._agents.keys())

    def status(self) -> list[dict]:
        return [{"name": name, "online": True} for name in self._agents]

    def call(self, agent_name: str, text: str) -> dict:
        """Invoke a specific agent by name, bypassing intent classification —
        what workflow steps use, since they already know which agent they want."""
        agent = self._agents.get(agent_name)
        if agent is None:
            return {"agent": agent_name, "reply": f"Unknown agent: {agent_name}", "status": "unknown_agent"}
        return agent.handle(text)

    def dispatch(self, text: str) -> dict:
        agent_name = self._llm.classify_intent(text, self.names())
        if agent_name is None:
            agent_name = next(
                (name for name, agent in self._agents.items() if agent.matches(text)),
                "general_knowledge",
            )
        agent = self._agents.get(agent_name, self._agents["general_knowledge"])
        return agent.handle(text)
