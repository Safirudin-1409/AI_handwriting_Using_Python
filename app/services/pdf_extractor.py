"""
PDF text extraction service.
Extracts text from uploaded PDF answer key files using pdfplumber.
"""

import logging
from pathlib import Path

import pdfplumber

logger = logging.getLogger(__name__)


def extract_text_from_pdf(pdf_path: str | Path) -> str:
    """
    Extract all text from a PDF file.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        The extracted text as a single string with pages separated by newlines.
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    logger.info("Extracting text from PDF: %s", pdf_path)

    pages_text = []
    with pdfplumber.open(str(path)) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text()
            if text:
                pages_text.append(text.strip())
                logger.info("  Page %d: %d characters extracted", i, len(text))
            else:
                logger.warning("  Page %d: no text found", i)

    full_text = "\n\n".join(pages_text)
    logger.info("Total PDF text: %d characters from %d pages", len(full_text), len(pages_text))

    if not full_text.strip():
        raise ValueError("Could not extract any text from the PDF. The file may be image-based.")

    return full_text
