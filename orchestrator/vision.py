import base64
import os
from pathlib import Path

import httpx

GEMINI_VISION_KEY = os.environ.get("GOOGLE_VISION_API_KEY") or os.environ.get("YOUTUBE_API_KEY")
SCREENSHOT_PATH = Path(__file__).parent / "screenshots" / "latest.png"


def analyze_image_cloud(path: str) -> str:
    """Cloud Vision — for a specific image you deliberately point Jarvis at.
    Never used for screenshots; those stay local (see ocr_screenshot_local)
    since a full-screen capture could show anything currently open."""
    if not GEMINI_VISION_KEY:
        raise RuntimeError(
            "No API key for Cloud Vision — set GOOGLE_VISION_API_KEY (or reuse YOUTUBE_API_KEY, "
            "same project) in .env.local."
        )
    image_bytes = Path(path).read_bytes()
    encoded = base64.b64encode(image_bytes).decode()
    try:
        resp = httpx.post(
            "https://vision.googleapis.com/v1/images:annotate",
            params={"key": GEMINI_VISION_KEY},
            json={
                "requests": [
                    {
                        "image": {"content": encoded},
                        "features": [{"type": "TEXT_DETECTION"}, {"type": "LABEL_DETECTION", "maxResults": 5}],
                    }
                ]
            },
            timeout=30,
        )
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 403:
            raise RuntimeError(
                "Cloud Vision needs billing enabled on the Google Cloud project — "
                "this feature is intentionally left unconfigured for now."
            ) from exc
        raise RuntimeError(f"Cloud Vision request failed: {exc}") from exc
    result = resp.json()["responses"][0]
    text = result.get("fullTextAnnotation", {}).get("text", "").strip()
    labels = [label["description"] for label in result.get("labelAnnotations", [])]
    parts = []
    if labels:
        parts.append("Contains: " + ", ".join(labels))
    if text:
        parts.append("Text found:\n" + text)
    return "\n".join(parts) if parts else "No text or recognizable content found in the image."


def ocr_screenshot_local() -> str:
    """Runs entirely on this machine via Tesseract (pytesseract) — screenshots
    never go to any cloud API, since a full-screen capture is uncontrolled
    content that could include anything open at the time."""
    if not SCREENSHOT_PATH.exists():
        return "No screenshot found — capture may have failed."
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        return "Local OCR isn't set up — pip install pytesseract pillow, and install the Tesseract engine itself."
    try:
        text = pytesseract.image_to_string(Image.open(SCREENSHOT_PATH)).strip()
    except pytesseract.TesseractNotFoundError:
        return (
            "Tesseract engine isn't installed — the Python package is present but the actual "
            "OCR binary is missing. Install it (e.g. `winget install UB-Mannheim.TesseractOCR`)."
        )
    return text if text else "Screenshot captured, but no readable text found in it."
