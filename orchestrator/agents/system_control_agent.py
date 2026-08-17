from agents.base import Agent
from approvals import ApprovalStore
from youtube import find_video_url

BASE_URL = "http://localhost:5100"


class SystemControlAgent(Agent):
    """Every action — launching an app, listing files, running a shell
    command — requires explicit approval before it executes. This agent
    never calls the System Control service directly; it only ever stages a
    PendingAction and returns it for the dashboard to show an Approve/Deny
    prompt. main.py's /approve endpoint is the only thing that actually
    calls the C# service."""

    name = "system_control"
    keywords = ["launch", "open app", "recent files", "run", "execute", "command"]

    def __init__(self, approvals: ApprovalStore):
        self._approvals = approvals

    def handle(self, text: str) -> dict:
        lowered = text.lower()
        if lowered.startswith("run:") or lowered.startswith("execute:"):
            command = text.split(":", 1)[1].strip()
            action = self._approvals.create(self.name, command, "/exec", BASE_URL)
            description = f'run the shell command: "{command}"'
        elif lowered in ("screenshot", "take a screenshot", "what's on my screen", "whats on my screen"):
            # Capture happens via System Control (/command), then local OCR
            # runs as a post-process step — never Cloud Vision, since a
            # full-screen capture is uncontrolled content.
            action = self._approvals.create(
                self.name, "screenshot", "/command", BASE_URL, post_process="ocr_local"
            )
            description = "take a screenshot and read the text on it (locally, not sent to any cloud API)"
        elif lowered.startswith("read this image "):
            path = text[len("read this image "):].strip()
            action = self._approvals.create(self.name, path, kind="vision")
            description = f'analyze the image at "{path}" using Cloud Vision'
        elif lowered.startswith("read image "):
            path = text[len("read image "):].strip()
            action = self._approvals.create(self.name, path, kind="vision")
            description = f'analyze the image at "{path}" using Cloud Vision'
        elif lowered.startswith("play "):
            title = text[5:].strip()
            video_url = find_video_url(title)
            if video_url:
                action = self._approvals.create(self.name, f"open {video_url}", "/command", BASE_URL)
                description = f'open "{title}" on YouTube'
            else:
                # No API key configured, or no match — same fallback C# already
                # has (a search-results page) still applies via /command.
                action = self._approvals.create(self.name, text, "/command", BASE_URL)
                description = f'search YouTube for "{title}" (no exact match found)'
        else:
            action = self._approvals.create(self.name, text, "/command", BASE_URL)
            description = f'do this: "{text}"'

        return {
            "agent": self.name,
            "reply": f"Jarvis wants to {description}. Approve?",
            "status": "needs_approval",
            "approval_id": action.id,
        }
