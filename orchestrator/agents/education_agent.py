from agents.base import Agent
from arxiv_search import search_papers
from llm import LLMClient
from websearch import search_as_text
from youtube import search_videos

LEARN_TRIGGERS = ["learn about", "explain", "research", "teach me", "how does", "what is"]

RESEARCH_SYSTEM_PROMPT = (
    "You are a research assistant synthesizing material from three source types: "
    "academic papers (arXiv), educational YouTube videos (transcripts), and general "
    "web sources. Write a clear explanation of the topic grounded in what these "
    "sources actually say — note where the sources agree, and flag anything where "
    "they diverge or where evidence is thin. Cite sources by name inline "
    "(e.g. \"per the arXiv paper on X\" or \"in the video on Y\"). 6-10 sentences."
)


def _fetch_transcript_snippet(video_id: str, max_chars: int = 1500) -> str | None:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi

        transcript = YouTubeTranscriptApi().fetch(video_id)
        text = " ".join(seg.text for seg in transcript)
        return text[:max_chars]
    except Exception:
        # Transcripts are frequently unavailable (disabled by uploader, auto-
        # captions off, region-locked) — a routine miss, not an error to surface.
        return None


class EducationAgent(Agent):
    """Two modes: the original LeetCode daily-challenge lookup, and a broader
    research pipeline (arXiv + YouTube transcripts + web search) for "learn
    about X" style requests. Public content either way, so both run on the
    cloud model — no local split needed."""

    name = "education"
    keywords = ["leetcode", "practice problem", "study", "streak", "learn", "explain", "research"]

    def __init__(self, llm: LLMClient):
        self._llm = llm

    def handle(self, text: str) -> dict:
        lowered = text.lower()
        if any(trigger in lowered for trigger in LEARN_TRIGGERS):
            return self._research_topic(text)

        query = text or "today's LeetCode daily coding challenge"
        raw_results = search_as_text(query)
        reply = self._llm.generate(
            f"Search results:\n{raw_results}\n\n"
            "Give the problem name, difficulty, and a one-sentence hint without spoiling the solution.",
            system="You are Jarvis, helping keep coding skills sharp for job interviews. Be concise.",
        )
        return {"agent": self.name, "reply": reply, "status": "ok"}

    def _research_topic(self, text: str) -> dict:
        topic = text
        for trigger in LEARN_TRIGGERS:
            topic = topic.lower().replace(trigger, "")
        topic = topic.strip() or text

        sections = []

        papers = search_papers(topic, max_results=3)
        if papers:
            sections.append(
                "Academic papers (arXiv):\n"
                + "\n".join(f"- {p['title']}: {p['summary']}" for p in papers)
            )

        videos = search_videos(f"{topic} explained", max_results=3)
        video_notes = []
        for video in videos[:2]:  # transcripts are long — cap how many we pull
            snippet = _fetch_transcript_snippet(video["videoId"])
            if snippet:
                video_notes.append(f"- \"{video['title']}\" (transcript excerpt): {snippet}")
        if video_notes:
            sections.append("YouTube videos:\n" + "\n".join(video_notes))

        web_results = search_as_text(topic, max_results=4)
        sections.append(f"General web sources:\n{web_results}")

        combined = "\n\n".join(sections)
        reply = self._llm.generate(f"Topic: {topic}\n\n{combined}", system=RESEARCH_SYSTEM_PROMPT)
        return {"agent": self.name, "reply": reply, "status": "ok"}
