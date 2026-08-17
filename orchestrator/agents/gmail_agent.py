from googleapiclient.discovery import build

from agents.base import Agent
from google_auth import get_credentials
from llm import LLMClient


class GmailAgent(Agent):
    """Lists recent unread subjects/senders. Summarizing that list runs on
    the local model specifically, not Gemini — email content is private."""

    name = "gmail"
    keywords = ["email", "gmail", "inbox", "reply to"]

    def __init__(self, llm: LLMClient):
        self._llm = llm

    def handle(self, text: str) -> dict:
        try:
            creds = get_credentials()
        except RuntimeError as exc:
            return {"agent": self.name, "reply": str(exc), "status": "not_configured"}

        service = build("gmail", "v1", credentials=creds)
        results = (
            service.users()
            .messages()
            .list(userId="me", labelIds=["INBOX", "UNREAD"], maxResults=5)
            .execute()
        )
        message_ids = results.get("messages", [])
        if not message_ids:
            return {"agent": self.name, "reply": "No unread messages.", "status": "ok"}

        lines = []
        for m in message_ids:
            msg = (
                service.users()
                .messages()
                .get(userId="me", id=m["id"], format="metadata", metadataHeaders=["From", "Subject"])
                .execute()
            )
            headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
            lines.append(f"- {headers.get('Subject', '(no subject)')} — from {headers.get('From', 'unknown')}")

        summary = self._llm.generate(
            "Summarize these unread email subject lines in 2-3 sentences:\n" + "\n".join(lines),
            system="You are Jarvis. Be concise.",
        )
        return {"agent": self.name, "reply": summary, "unread": lines, "status": "ok"}
