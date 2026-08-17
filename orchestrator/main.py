from pathlib import Path

from dotenv import load_dotenv

# Must run before any other local import — auth.py, llm.py, and gemini.py all
# read their config from the environment at import time, so .env.local has to
# be loaded first or they'll raise/fall back to defaults before ever seeing it.
load_dotenv(Path(__file__).parent / ".env.local")

from fastapi import Depends, FastAPI, HTTPException, UploadFile  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import Response  # noqa: E402
from pydantic import BaseModel  # noqa: E402

import httpx  # noqa: E402

from agents.calendar_agent import CalendarAgent  # noqa: E402
from agents.canvas_study_agent import CanvasStudyAgent  # noqa: E402
from agents.drive_agent import DriveAgent  # noqa: E402
from agents.education_agent import EducationAgent  # noqa: E402
from agents.general_knowledge import GeneralKnowledgeAgent  # noqa: E402
from agents.gmail_agent import GmailAgent  # noqa: E402
from agents.http_agent import HttpAgent  # noqa: E402
from agents.job_application_agent import JobApplicationAgent  # noqa: E402
from agents.news_agent import NewsAgent  # noqa: E402
from agents.stocks_agent import StocksAgent  # noqa: E402
from agents.system_control_agent import SystemControlAgent  # noqa: E402
from approvals import ApprovalStore  # noqa: E402
from auth import authenticate, has_account, register_first_account, require_auth  # noqa: E402
from db import init_db  # noqa: E402
from gemini import GeminiLLM  # noqa: E402
from llm import LocalLLM  # noqa: E402
from registry import Registry  # noqa: E402
from stt import transcribe  # noqa: E402
from tts import synthesize  # noqa: E402
from vision import analyze_image_cloud, ocr_screenshot_local  # noqa: E402
from workflow import WorkflowEngine  # noqa: E402

app = FastAPI(title="Jarvis Orchestrator")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # dashboard dev server
    allow_methods=["*"],
    allow_headers=["*"],
)

# Local model: intent routing (sees every request before we know its
# destination) plus anything touching private data — Gmail, Calendar, Stocks.
# Cloud model (Gemini): anything that isn't private — General Knowledge, News,
# Education. GeminiLLM only raises if actually called without an API key, so
# startup doesn't break before that key is configured. Gemini isn't free past
# its rate-limited tier — keep an eye on usage since these three agents hit it.
local_llm = LocalLLM()
cloud_llm = GeminiLLM()
approvals = ApprovalStore()

registry = Registry(local_llm)  # intent classification always stays local
for agent in [
    GeneralKnowledgeAgent(cloud_llm),
    GmailAgent(local_llm),
    CalendarAgent(local_llm),
    DriveAgent(local_llm),
    NewsAgent(cloud_llm),
    EducationAgent(cloud_llm),
    StocksAgent(local_llm, cloud_llm),
    CanvasStudyAgent(),
    JobApplicationAgent(cloud_llm),
    # System Control never runs anything directly — every action is staged
    # as a PendingAction and only executes after /approve is called. Games
    # and Files & Projects are read-only/informational, so they keep the
    # plain HttpAgent (immediate, no approval needed). HttpAgent degrades to
    # a clear "not running" reply if a service isn't up yet.
    SystemControlAgent(approvals),
    HttpAgent("games", ["game", "play", "steam", "xbox"], "http://localhost:5101"),
    HttpAgent("files_projects", ["project", "stale", "files", "repo status"], "http://localhost:5102"),
]:
    registry.register(agent)

workflows = WorkflowEngine(registry)

# Example fan-out workflow: three agents run in parallel, results merged into
# one list. Demonstrates the "merge" step — a plain dispatch() can't do this,
# since it routes to exactly one agent.
MORNING_BRIEFING = {
    "type": "merge",
    "steps": [
        {"type": "agent", "agent": "stocks", "text": "daily digest"},
        {"type": "agent", "agent": "news", "text": "today's headlines"},
        {"type": "agent", "agent": "calendar", "text": "what's on my calendar today"},
    ],
}


@app.on_event("startup")
def startup() -> None:
    init_db()


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str


class DispatchRequest(BaseModel):
    text: str


class WorkflowRequest(BaseModel):
    step: dict


class SpeakRequest(BaseModel):
    text: str


@app.get("/auth/status")
def auth_status():
    """The dashboard checks this on load to decide whether to show the
    account-setup screen or the normal login form."""
    return {"configured": has_account()}


@app.post("/auth/register")
def register(body: RegisterRequest):
    """First-run only — creates the single dashboard account. Returns 409 if
    one already exists, so this can't be used as an open signup endpoint."""
    if len(body.password) < 8:
        raise HTTPException(status_code=422, detail="Password must be at least 8 characters")
    token = register_first_account(body.username, body.password)
    if token is None:
        raise HTTPException(status_code=409, detail="An account already exists — sign in instead")
    return {"token": token}


@app.post("/auth/login")
def login(body: LoginRequest):
    token = authenticate(body.username, body.password)
    if token is None:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return {"token": token}


@app.get("/agents")
def list_agents(user: str = Depends(require_auth)):
    return {"agents": registry.status()}


@app.get("/jobs")
def list_jobs(user: str = Depends(require_auth)):
    """Structured job listings for the Job Hunt dashboard section — reads the
    same jobs.json the agent uses, no LLM call needed for a plain listing."""
    import json

    from agents.job_application_agent import JOBS_JSON

    if not JOBS_JSON.exists():
        return {"jobs": []}
    return {"jobs": json.loads(JOBS_JSON.read_text())}


@app.get("/stocks/history")
def stocks_history(user: str = Depends(require_auth)):
    """Real 5-day closing prices per watchlist ticker, for sparkline charts —
    direct yfinance call, no LLM involved, same privacy footing as the price
    lookups StocksAgent already does (a market-data request, not a cloud AI call)."""
    import json

    import yfinance as yf

    from agents.stocks_agent import WATCHLIST_PATH

    if not WATCHLIST_PATH.exists():
        return {"history": {}}
    tickers = json.loads(WATCHLIST_PATH.read_text()).get("tickers", [])
    history = {}
    for ticker in tickers:
        try:
            closes = yf.Ticker(ticker).history(period="5d")["Close"].tolist()
            history[ticker] = [round(c, 2) for c in closes]
        except Exception:
            history[ticker] = []
    return {"history": history}


@app.post("/transcribe")
async def transcribe_audio(file: UploadFile, user: str = Depends(require_auth)):
    """Laptop-mic path: browser records audio and posts it here instead of
    using the browser's built-in Web Speech API, which (in Chrome/Edge) sends
    your voice to Google's servers — faster-whisper runs this entirely on
    this machine, matching the same privacy guarantee as the local agents."""
    audio_bytes = await file.read()
    suffix = "." + (file.filename.rsplit(".", 1)[-1] if file.filename and "." in file.filename else "webm")
    text = transcribe(audio_bytes, suffix=suffix)
    return {"text": text}


@app.post("/speak")
def speak(body: SpeakRequest, user: str = Depends(require_auth)):
    """Text-to-speech via Piper — runs entirely on this machine (ONNX, CPU),
    so replies from private agents never leave the device to be spoken,
    unlike a cloud TTS API. Returns raw WAV bytes."""
    try:
        audio = synthesize(body.text)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return Response(content=audio, media_type="audio/wav")


@app.post("/dispatch")
def dispatch(body: DispatchRequest, user: str = Depends(require_auth)):
    return registry.dispatch(body.text)


@app.post("/approve/{action_id}")
def approve_action(action_id: str, user: str = Depends(require_auth)):
    """The only place a System Control action actually executes. Pulls the
    staged command and either forwards it to the C# service (kind="http") or
    calls a Python function directly (kind="vision", for Cloud Vision — no
    native service involved). The agent layer's only job is to stage, never
    execute."""
    action = approvals.pop(action_id)
    if action is None:
        raise HTTPException(status_code=404, detail="No such pending action (already handled, or expired on restart)")

    if action.kind == "vision":
        try:
            reply = analyze_image_cloud(action.text)
        except (RuntimeError, OSError) as exc:
            raise HTTPException(status_code=502, detail=str(exc))
        return {"agent": action.agent, "reply": reply, "status": "ok"}

    try:
        resp = httpx.post(f"{action.base_url}{action.endpoint}", json={"text": action.text}, timeout=30)
        resp.raise_for_status()
        result = resp.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"System Control unreachable: {exc}")

    if action.post_process == "ocr_local":
        ocr_text = ocr_screenshot_local()
        result["reply"] = f"{result.get('reply', '')}\n\n{ocr_text}".strip()

    return result


@app.post("/deny/{action_id}")
def deny_action(action_id: str, user: str = Depends(require_auth)):
    action = approvals.pop(action_id)
    if action is None:
        raise HTTPException(status_code=404, detail="No such pending action")
    return {"agent": action.agent, "reply": "Cancelled.", "status": "denied"}


@app.post("/workflow")
def run_workflow(body: WorkflowRequest, user: str = Depends(require_auth)):
    """Run an arbitrary agent/sequence/merge/loop/conditional step tree.
    See workflow.py for the step shapes."""
    return {"result": workflows.run(body.step)}


@app.post("/workflows/morning-briefing")
def morning_briefing(user: str = Depends(require_auth)):
    """Convenience wrapper around the built-in example workflow."""
    return {"result": workflows.run(MORNING_BRIEFING)}
