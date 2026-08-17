from agents.base import Agent
from llm import LLMClient
from websearch import search_as_text

TREND_TRIGGERS = ["trend", "trending", "emerging"]

# Adapted from the "Trend Researcher" persona in Anas-Khan93/ai-agency-agents —
# that version assumes tools Jarvis doesn't have (SEMrush, Ahrefs, CB Insights,
# statistical confidence intervals from real analytics data). What's actually
# achievable with DuckDuckGo + an LLM is qualitative pattern-spotting across
# several searches, not the quantitative rigor the original persona claims —
# so this keeps the "look across multiple angles for emerging signals"
# methodology and drops the fabricated precision.
TREND_SYSTEM_PROMPT = (
    "You are a trend researcher. You'll be given search results from several "
    "related queries on one topic. Identify patterns that show up across "
    "multiple sources — what's gaining momentum, recurring themes, and any "
    "notable disagreement between sources. Be direct about uncertainty: this "
    "is a qualitative read from web search, not a statistical analysis, so "
    "don't invent confidence numbers. 4-6 sentences."
)


class NewsAgent(Agent):
    """DuckDuckGo (free, keyless) does the actual web search; Gemini
    summarizes the results. Not private, so both steps run on the cloud
    model — DuckDuckGo isn't an AI provider, so no local split needed there."""

    name = "news"
    keywords = ["news", "articles", "headlines", "read today", "trend", "trending"]

    def __init__(self, llm: LLMClient):
        self._llm = llm

    def handle(self, text: str) -> dict:
        lowered = text.lower()
        if any(trigger in lowered for trigger in TREND_TRIGGERS):
            return self._research_trend(text)

        query = text or "today's top news headlines"
        raw_results = search_as_text(query)
        reply = self._llm.generate(
            f"Search results:\n{raw_results}\n\nSummarize these into 4-6 concise bullet points.",
            system="You are Jarvis, a personal assistant. Be concise and factual.",
        )
        return {"agent": self.name, "reply": reply, "status": "ok"}

    def _research_trend(self, text: str) -> dict:
        topic = text
        for trigger in TREND_TRIGGERS:
            topic = topic.lower().replace(trigger, "")
        topic = topic.replace("in", "", 1).strip() or text

        angles = [topic, f"{topic} 2026", f"{topic} emerging"]
        combined = "\n\n".join(f"Query: {angle}\n{search_as_text(angle, max_results=4)}" for angle in angles)

        reply = self._llm.generate(
            f"Search results from {len(angles)} related queries:\n{combined}",
            system=TREND_SYSTEM_PROMPT,
        )
        return {"agent": self.name, "reply": reply, "status": "ok"}
