"""
API router for answer key CRUD operations.
"""

import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import ALLOWED_ANSWER_KEY_EXTENSIONS, ANSWER_KEYS_DIR, MAX_UPLOAD_SIZE_MB
from app.models.schemas import AnswerKey
from app.services.pdf_extractor import extract_text_from_pdf
from app.utils.helpers import (
    save_answer_key,
    load_answer_key,
    list_answer_keys,
    delete_answer_key,
)

router = APIRouter(prefix="/api/answer-keys", tags=["Answer Keys"])


# ── PDF Upload ──────────────────────────────────────────────────────────────

@router.post("/upload-pdf", response_model=AnswerKey)
async def upload_answer_key_pdf(
    file: UploadFile = File(..., description="Answer key PDF (typed/digital text)"),
    title: str = Form(..., description="Title of the exam/test"),
    subject: str = Form("", description="Subject name (optional)"),
):
    """
    Upload a typed PDF as the answer key.
    Extracts all text via pdfplumber and stores it for direct Groq comparison.
    No JSON parsing required — the raw text is sent straight to the AI.
    """
    # Validate extension
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_ANSWER_KEY_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Only PDF files are accepted for answer keys. Got: '{ext}'"
        )

    # Validate size
    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max: {MAX_UPLOAD_SIZE_MB} MB"
        )

    # Save PDF to answer_keys dir
    pdf_path = ANSWER_KEYS_DIR / f"ak_{uuid.uuid4().hex[:8]}.pdf"
    pdf_path.write_bytes(content)

    try:
        # Extract raw text with pdfplumber
        raw_text = extract_text_from_pdf(str(pdf_path))
    except Exception as e:
        pdf_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=422,
            detail=f"Could not extract text from PDF: {e}"
        )

    # Build and save the AnswerKey (no structured questions — raw_text mode)
    answer_key = AnswerKey(
        title=title.strip(),
        subject=subject.strip(),
        raw_text=raw_text,
        questions=[],   # empty — grading uses raw_text directly
    )
    saved = save_answer_key(answer_key)
    return saved


# ── JSON CRUD ───────────────────────────────────────────────────────────────

@router.post("/", response_model=AnswerKey)
async def create_answer_key(answer_key: AnswerKey):
    """Create a new answer key from structured JSON."""
    saved = save_answer_key(answer_key)
    return saved


@router.get("/")
async def get_all_answer_keys():
    """List all saved answer keys."""
    return list_answer_keys()


@router.get("/{key_id}", response_model=AnswerKey)
async def get_answer_key(key_id: str):
    """Get a specific answer key by ID."""
    key = load_answer_key(key_id)
    if key is None:
        raise HTTPException(status_code=404, detail=f"Answer key '{key_id}' not found")
    return key


@router.put("/{key_id}", response_model=AnswerKey)
async def update_answer_key(key_id: str, answer_key: AnswerKey):
    """Update an existing answer key."""
    existing = load_answer_key(key_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Answer key '{key_id}' not found")
    answer_key.id = key_id
    saved = save_answer_key(answer_key)
    return saved


@router.delete("/{key_id}")
async def remove_answer_key(key_id: str):
    """Delete an answer key."""
    deleted = delete_answer_key(key_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Answer key '{key_id}' not found")
    return {"message": f"Answer key '{key_id}' deleted"}
