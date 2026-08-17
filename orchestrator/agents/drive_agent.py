import io

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseUpload

from agents.base import Agent
from google_auth import get_credentials
from llm import LLMClient


class DriveAgent(Agent):
    """Search/read runs against your whole Drive (drive.readonly). Saving new
    files uses drive.file — a scope that only ever grants access to files
    Jarvis itself creates; it can't browse or touch anything else in your
    Drive even though it's technically a write scope. All content reasoning
    stays on the local model, same privacy rule as Gmail/Calendar — Drive
    content never reaches Gemini."""

    name = "drive"
    keywords = ["drive", "document", "find that doc", "find my file"]

    def __init__(self, llm: LLMClient):
        self._llm = llm

    def handle(self, text: str) -> dict:
        try:
            creds = get_credentials()
        except RuntimeError as exc:
            return {"agent": self.name, "reply": str(exc), "status": "not_configured"}

        query = text
        for prefix in ("find ", "search for ", "look for "):
            if query.lower().startswith(prefix):
                query = query[len(prefix):]
                break
        safe_query = query.replace("'", "\\'").replace("\\", "\\\\")

        service = build("drive", "v3", credentials=creds)
        try:
            results = (
                service.files()
                .list(
                    q=f"name contains '{safe_query}' and trashed = false",
                    pageSize=5,
                    fields="files(id, name, mimeType, modifiedTime)",
                )
                .execute()
            )
        except HttpError as exc:
            if exc.status_code == 403:
                return {
                    "agent": self.name,
                    "reply": (
                        "Drive access needs a fresh consent — the saved token predates the "
                        "Drive scopes. Run `python scripts/google_auth_setup.py` again."
                    ),
                    "status": "not_configured",
                }
            return {"agent": self.name, "reply": f"Drive search failed: {exc}", "status": "error"}
        files = results.get("files", [])
        if not files:
            return {"agent": self.name, "reply": f'No files found matching "{query}".', "status": "ok"}

        lines = [f"- {f['name']} ({f['mimeType'].rsplit('.', 1)[-1]})" for f in files]
        summary = self._llm.generate(
            "Summarize this Drive search result list in 1-2 sentences:\n" + "\n".join(lines),
            system="You are Jarvis. Be concise.",
        )
        return {"agent": self.name, "reply": summary, "files": lines, "status": "ok"}

    def save_file(self, filename: str, content: str, mime_type: str = "text/plain") -> str:
        """Used by JobApplicationAgent to stash generated cover letters into
        Drive. Uses drive.file specifically — narrower than the readonly
        scope used for search, this can only ever manage files it creates."""
        creds = get_credentials()
        service = build("drive", "v3", credentials=creds)
        media = MediaIoBaseUpload(io.BytesIO(content.encode()), mimetype=mime_type)
        result = service.files().create(body={"name": filename}, media_body=media, fields="id").execute()
        return result["id"]
