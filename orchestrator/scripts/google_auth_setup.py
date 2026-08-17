"""One-off interactive setup. Run from orchestrator/: `python scripts/google_auth_setup.py`
Opens your browser for Google's consent screen, then caches a refresh token
so GmailAgent/CalendarAgent never need to do this again."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from google_auth import run_consent_flow  # noqa: E402

run_consent_flow()
print("Google credentials saved — Gmail and Calendar agents are ready.")
