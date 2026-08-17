import os
import subprocess
import sys
import tempfile
from pathlib import Path

VOICES_DIR = Path(__file__).parent / "voices"
PIPER_VOICE = os.environ.get("PIPER_VOICE", "en_US-lessac-medium")
MODEL_PATH = VOICES_DIR / f"{PIPER_VOICE}.onnx"
CONFIG_PATH = VOICES_DIR / f"{PIPER_VOICE}.onnx.json"

# The venv isn't activated when uvicorn is launched via `.venv\Scripts\python.exe`
# directly, so a bare "piper" on PATH would fail — resolve it next to whichever
# python is actually running this process instead.
_PIPER_EXE_NAME = "piper.exe" if sys.platform == "win32" else "piper"
_venv_piper = Path(sys.executable).parent / _PIPER_EXE_NAME
PIPER_EXECUTABLE = str(_venv_piper) if _venv_piper.exists() else "piper"


def synthesize(text: str) -> bytes:
    """Runs entirely on this machine via Piper (ONNX, CPU) — no text ever
    leaves the device, unlike a cloud TTS API. Returns WAV bytes."""
    if not MODEL_PATH.exists():
        raise RuntimeError(
            f"Piper voice '{PIPER_VOICE}' not found — run "
            f"`.venv\\Scripts\\python.exe -m piper.download_voices {PIPER_VOICE} --download-dir voices` first."
        )
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        subprocess.run(
            [PIPER_EXECUTABLE, "-m", str(MODEL_PATH), "-c", str(CONFIG_PATH), "-f", tmp_path],
            input=text.encode(),
            check=True,
            capture_output=True,
        )
        return Path(tmp_path).read_bytes()
    finally:
        os.unlink(tmp_path)
