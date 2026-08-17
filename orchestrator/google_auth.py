from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

CREDENTIALS_DIR = Path(__file__).parent / "credentials"
CLIENT_SECRET_PATH = CREDENTIALS_DIR / "google_client_secret.json"
TOKEN_PATH = CREDENTIALS_DIR / "google_token.json"

# Narrowest scopes that cover what each agent actually does — read + draft
# for Gmail, read-only for Calendar, read + app-created-files-only for Drive
# (drive.file can never see or touch files Jarvis didn't create itself, even
# though it's a "write" scope). One shared token covers all of it so you only
# go through the consent screen once. Adding a new scope here means the old
# token no longer covers it — re-run scripts/google_auth_setup.py after.
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/drive.file",
]


def run_consent_flow() -> None:
    """One-time, interactive — opens a browser for you to approve access,
    then caches a refresh token so nothing needs this again. Run manually:
    `python scripts/google_auth_setup.py`. Never called from a web request;
    a FastAPI handler can't pop open your browser and wait on it."""
    if not CLIENT_SECRET_PATH.exists():
        raise RuntimeError(
            f"{CLIENT_SECRET_PATH} not found — download the OAuth client JSON from "
            "Google Cloud Console (Desktop app type) and save it there first."
        )
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET_PATH), SCOPES)
    creds = flow.run_local_server(port=0)
    TOKEN_PATH.write_text(creds.to_json())


def get_credentials() -> Credentials:
    """Used by every Google-backed agent on every real request. Refreshes a
    stale token silently; raises a clear error if consent was never granted
    or the saved token predates a scope that was added to SCOPES since —
    a refresh token is bound to its original consent grant and can't
    silently pick up new scopes, so that case needs fresh consent, not a
    retry."""
    if not TOKEN_PATH.exists():
        raise RuntimeError(
            "No Google credentials yet — run `python scripts/google_auth_setup.py` once "
            "to grant access via your browser."
        )
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError as exc:
            raise RuntimeError(
                "Google token can't cover a scope that was added after it was created — "
                "run `python scripts/google_auth_setup.py` again to re-consent."
            ) from exc
        TOKEN_PATH.write_text(creds.to_json())
    return creds
