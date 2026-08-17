import os
import tempfile

STT_MODEL_SIZE = os.environ.get("STT_MODEL_SIZE", "small")

_model = None


def _get_model():
    """Lazy-loaded so importing this module (or starting the orchestrator)
    doesn't pay the model-load cost until the mic is actually used, and so a
    machine without faster-whisper's dependencies installed can still run
    every other agent."""
    global _model
    if _model is None:
        from faster_whisper import WhisperModel

        # int8 keeps this fast on CPU too, not just GPU — the mic path
        # shouldn't require the same VRAM the local chat model already uses.
        _model = WhisperModel(STT_MODEL_SIZE, device="auto", compute_type="int8")
    return _model


def transcribe(audio_bytes: bytes, suffix: str = ".webm") -> str:
    """Runs entirely on this machine — audio never leaves it. `suffix` should
    match the browser's actual recording format (webm/opus by default from
    MediaRecorder) since faster-whisper shells out to ffmpeg for decoding."""
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name
    try:
        segments, _info = _get_model().transcribe(tmp_path)
        return " ".join(segment.text.strip() for segment in segments).strip()
    finally:
        os.unlink(tmp_path)
