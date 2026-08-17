import uuid
from dataclasses import dataclass, field


@dataclass
class PendingAction:
    agent: str
    text: str
    endpoint: str  # "/command" or "/exec" on the target service — unused when kind="vision"
    base_url: str
    kind: str = "http"  # "http" forwards to base_url+endpoint; "vision" calls a Python function directly
    post_process: str | None = None  # e.g. "ocr_local" — runs after an http action's response comes back
    id: str = field(default_factory=lambda: uuid.uuid4().hex)


class ApprovalStore:
    """In-memory pending-action queue — fine for a single-user local app; a
    restart clears anything unapproved, which is the right default for
    actions this sensitive rather than persisting them across sessions."""

    def __init__(self):
        self._pending: dict[str, PendingAction] = {}

    def create(
        self,
        agent: str,
        text: str,
        endpoint: str = "",
        base_url: str = "",
        kind: str = "http",
        post_process: str | None = None,
    ) -> PendingAction:
        action = PendingAction(
            agent=agent, text=text, endpoint=endpoint, base_url=base_url, kind=kind, post_process=post_process
        )
        self._pending[action.id] = action
        return action

    def get(self, action_id: str) -> PendingAction | None:
        return self._pending.get(action_id)

    def pop(self, action_id: str) -> PendingAction | None:
        return self._pending.pop(action_id, None)
