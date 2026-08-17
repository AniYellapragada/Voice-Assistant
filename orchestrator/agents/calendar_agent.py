import datetime

from googleapiclient.discovery import build

from agents.base import Agent
from google_auth import get_credentials
from llm import LLMClient


class CalendarAgent(Agent):
    """Lists today's events. Summarizing them runs on the local model
    specifically, not Gemini — calendar contents are private."""

    name = "calendar"
    keywords = ["calendar", "schedule", "meeting", "event"]

    def __init__(self, llm: LLMClient):
        self._llm = llm

    def handle(self, text: str) -> dict:
        try:
            creds = get_credentials()
        except RuntimeError as exc:
            return {"agent": self.name, "reply": str(exc), "status": "not_configured"}

        service = build("calendar", "v3", credentials=creds)
        now = datetime.datetime.utcnow()
        start_of_day = datetime.datetime(now.year, now.month, now.day).isoformat() + "Z"
        end_of_day = (datetime.datetime(now.year, now.month, now.day) + datetime.timedelta(days=1)).isoformat() + "Z"

        events_result = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=start_of_day,
                timeMax=end_of_day,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
        events = events_result.get("items", [])
        if not events:
            return {"agent": self.name, "reply": "Nothing on your calendar today.", "status": "ok"}

        lines = []
        for event in events:
            start = event["start"].get("dateTime", event["start"].get("date"))
            lines.append(f"- {event.get('summary', '(no title)')} at {start}")

        summary = self._llm.generate(
            "Summarize today's schedule in 2-3 sentences:\n" + "\n".join(lines),
            system="You are Jarvis. Be concise.",
        )
        return {"agent": self.name, "reply": summary, "events": lines, "status": "ok"}
