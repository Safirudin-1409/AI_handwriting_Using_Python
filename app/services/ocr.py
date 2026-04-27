"""
OCR service using Mistral Cloud Vision API with Groq fallback.
Sends handwritten answer sheet images to Mistral's vision model
and returns the extracted text. If Mistral rate-limits (429),
automatically falls back to Groq's vision model.
"""

import base64
import logging
import time
from pathlib import Path

from mistralai import Mistral
from mistralai.models.sdkerror import SDKError
from groq import Groq

from app.config import MISTRAL_API_KEY, GROQ_API_KEY

logger = logging.getLogger(__name__)

# ─── OCR Prompt ────────────────────────────────────────────────────────────────
_OCR_PROMPT = (
    "Extract ALL handwritten text from this answer sheet image. "
    "Preserve the original formatting including question numbers, "
    "option letters (A, B, C, D), and paragraph answers. "
    "Return the text exactly as written by the student. "
    "Do not add any commentary — only the extracted text."
)

# ─── Clients (lazy singletons) ─────────────────────────────────────────────────
_mistral_client: Mistral | None = None
_groq_client: Groq | None = None


def _get_mistral_client() -> Mistral:
    global _mistral_client
    if _mistral_client is None:
        if not MISTRAL_API_KEY:
            raise ValueError(
                "MISTRAL_API_KEY is not set. Get your key from https://console.mistral.ai"
            )
        _mistral_client = Mistral(api_key=MISTRAL_API_KEY)
    return _mistral_client


def _get_groq_client() -> Groq:
    global _groq_client
    if _groq_client is None:
        if not GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY is not set. Get your key from https://console.groq.com"
            )
        _groq_client = Groq(api_key=GROQ_API_KEY)
    return _groq_client


# ─── Helpers ───────────────────────────────────────────────────────────────────

def _image_to_base64(image_path: str | Path) -> str:
    """Read an image file and return its base64-encoded string."""
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
    return base64.b64encode(path.read_bytes()).decode("utf-8")


def _get_mime_type(image_path: str | Path) -> str:
    """Determine MIME type from file extension."""
    ext = Path(image_path).suffix.lower()
    mime_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".bmp": "image/bmp",
        ".tiff": "image/tiff",
        ".webp": "image/webp",
    }
    return mime_map.get(ext, "image/jpeg")


# ─── Provider implementations ──────────────────────────────────────────────────

def _ocr_with_mistral(data_url: str, image_path: str | Path) -> str:
    """Run OCR via Mistral Vision API. Raises SDKError on failure."""
    client = _get_mistral_client()
    logger.info("Sending image to Mistral Vision API for OCR: %s", image_path)
    response = client.chat.complete(
        model="pixtral-large-latest",
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": data_url},
                    {"type": "text", "text": _OCR_PROMPT},
                ],
            }
        ],
    )
    return response.choices[0].message.content.strip()


def _ocr_with_groq(data_url: str, image_path: str | Path) -> str:
    """Run OCR via Groq Vision API as fallback."""
    client = _get_groq_client()
    logger.info("Sending image to Groq Vision API for OCR (fallback): %s", image_path)
    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": data_url},
                    },
                    {"type": "text", "text": _OCR_PROMPT},
                ],
            }
        ],
        max_tokens=4096,
    )
    return response.choices[0].message.content.strip()


# ─── Core OCR Function ─────────────────────────────────────────────────────────

def extract_text_from_image(image_path: str | Path) -> str:
    """
    Extract handwritten text from an answer sheet image.

    Tries Mistral Vision first (up to 2 retries on 429).
    If still rate-limited, automatically falls back to Groq Vision.

    Args:
        image_path: Path to the uploaded answer sheet image.

    Returns:
        The extracted text as a string.
    """
    b64_image = _image_to_base64(image_path)
    mime_type = _get_mime_type(image_path)
    data_url = f"data:{mime_type};base64,{b64_image}"

    # ── Try Mistral with retries on rate-limit ──────────────────────────────
    max_retries = 2
    for attempt in range(max_retries):
        try:
            text = _ocr_with_mistral(data_url, image_path)
            logger.info("Mistral OCR extracted %d characters", len(text))
            return text
        except SDKError as e:
            is_rate_limited = "429" in str(e) or "rate_limited" in str(e).lower()
            if is_rate_limited and attempt < max_retries - 1:
                delay = 4 * (2 ** attempt)   # 4s, then 8s
                logger.warning(
                    "Mistral rate limit hit. Retrying in %ds... (attempt %d/%d)",
                    delay, attempt + 1, max_retries,
                )
                time.sleep(delay)
            elif is_rate_limited:
                logger.warning(
                    "Mistral rate limit persists after %d retries. Falling back to Groq Vision.",
                    max_retries,
                )
                break  # fall through to Groq
            else:
                raise  # non-rate-limit error — bubble it up

    # ── Groq fallback ───────────────────────────────────────────────────────
    text = _ocr_with_groq(data_url, image_path)
    logger.info("Groq OCR (fallback) extracted %d characters", len(text))
    return text
