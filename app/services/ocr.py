"""
OCR service using Mistral Cloud Vision API.
Sends handwritten answer sheet images to Mistral's vision model
and returns the extracted text.
"""

import base64
import logging
from pathlib import Path

from mistralai import Mistral

from app.config import MISTRAL_API_KEY

logger = logging.getLogger(__name__)

# ─── Mistral Client ────────────────────────────────────────────────────────
_client: Mistral | None = None


def _get_client() -> Mistral:
    """Get or create the Mistral client (singleton)."""
    global _client
    if _client is None:
        if not MISTRAL_API_KEY:
            raise ValueError(
                "MISTRAL_API_KEY is not set. "
                "Get your key from https://console.mistral.ai"
            )
        _client = Mistral(api_key=MISTRAL_API_KEY)
    return _client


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


# ─── Core OCR Function ─────────────────────────────────────────────────────

def extract_text_from_image(image_path: str | Path) -> str:
    """
    Extract handwritten text from an answer sheet image using Mistral Vision.

    Args:
        image_path: Path to the uploaded answer sheet image.

    Returns:
        The extracted text as a string.
    """
    client = _get_client()

    b64_image = _image_to_base64(image_path)
    mime_type = _get_mime_type(image_path)
    data_url = f"data:{mime_type};base64,{b64_image}"

    logger.info("Sending image to Mistral Vision API for OCR: %s", image_path)

    response = client.chat.complete(
        model="pixtral-large-latest",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": data_url,
                    },
                    {
                        "type": "text",
                        "text": (
                            "Extract ALL handwritten text from this answer sheet image. "
                            "Preserve the original formatting including question numbers, "
                            "option letters (A, B, C, D), and paragraph answers. "
                            "Return the text exactly as written by the student. "
                            "Do not add any commentary — only the extracted text."
                        ),
                    },
                ],
            }
        ],
    )

    extracted_text = response.choices[0].message.content.strip()
    logger.info("Mistral OCR extracted %d characters", len(extracted_text))
    return extracted_text
