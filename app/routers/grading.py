"""
API router for the full grading pipeline.
"""

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import (
    ALLOWED_EXTENSIONS,
    ALLOWED_ANSWER_KEY_EXTENSIONS,
    MAX_UPLOAD_SIZE_MB,
    UPLOAD_DIR,
)
from app.services.ocr import extract_text_from_image
from app.services.grader import evaluate_answers
from app.services.emailer import send_result_email
from app.services.pdf_extractor import extract_text_from_pdf
from app.models.schemas import AnswerKey, EvaluationResult
from app.utils.helpers import load_answer_key, save_evaluation_result

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/grade", tags=["Grading"])


# ── Direct one-shot endpoint (PDF answer key + student image in one request) ─

@router.post("/direct", response_model=EvaluationResult)
async def grade_direct(
    answer_key: UploadFile = File(..., description="Answer key PDF (typed/digital text)"),
    answer_sheet: UploadFile = File(..., description="Handwritten answer sheet image"),
    email: str = Form("", description="Student email (optional)"),
):
    """
    One-shot grading pipeline — no pre-saved answer key needed:
    1. Accept answer key PDF + student answer sheet image in one request
    2. Extract answer key text via pdfplumber
    3. Extract student answers via Mistral Vision OCR
    4. Grade both together using Groq LLM
    5. Optionally send results via Gmail
    """
    # ── Validate answer key PDF ──────────────────────────────────────────
    key_ext = Path(answer_key.filename or "").suffix.lower()
    if key_ext not in ALLOWED_ANSWER_KEY_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Answer key must be a PDF. Got: '{key_ext}'"
        )

    # ── Validate answer sheet image ──────────────────────────────────────
    sheet_ext = Path(answer_sheet.filename or "").suffix.lower()
    if sheet_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Answer sheet must be an image "
                f"({', '.join(ALLOWED_EXTENSIONS)}). Got: '{sheet_ext}'"
            )
        )

    # ── Read & size-check both files ─────────────────────────────────────
    key_content = await answer_key.read()
    sheet_content = await answer_sheet.read()
    limit = MAX_UPLOAD_SIZE_MB * 1024 * 1024

    if len(key_content) > limit:
        raise HTTPException(
            status_code=400,
            detail=f"Answer key too large. Max: {MAX_UPLOAD_SIZE_MB} MB"
        )
    if len(sheet_content) > limit:
        raise HTTPException(
            status_code=400,
            detail=f"Answer sheet too large. Max: {MAX_UPLOAD_SIZE_MB} MB"
        )

    # ── Save files temporarily ───────────────────────────────────────────
    uid = uuid.uuid4().hex[:8]
    pdf_path = UPLOAD_DIR / f"ak_{uid}{key_ext}"
    sheet_path = UPLOAD_DIR / f"sheet_{uid}{sheet_ext}"
    pdf_path.write_bytes(key_content)
    sheet_path.write_bytes(sheet_content)

    try:
        # Step 1: Extract answer key text from PDF
        logger.info("Step 1: Extracting answer key text from PDF...")
        key_raw_text = extract_text_from_pdf(str(pdf_path))

        # Build in-memory AnswerKey (raw_text mode — no DB save needed)
        answer_key_obj = AnswerKey(
            title=answer_key.filename or "Uploaded Answer Key",
            raw_text=key_raw_text,
            questions=[],
        )

        # Step 2: OCR the student answer sheet via Mistral Vision
        logger.info("Step 2: Extracting student answers via Mistral OCR...")
        extracted_text = extract_text_from_image(str(sheet_path))

        # Step 3: Groq LLM Evaluation
        logger.info("Step 3: Grading with Groq LLM...")
        result = evaluate_answers(extracted_text, answer_key_obj)

        result.answer_key_title = answer_key.filename or "Uploaded PDF"
        result.image_filename = answer_sheet.filename or ""
        result.student_email = email
        result.raw_ocr_text = extracted_text

        # Step 4: Send email (if provided)
        if email:
            logger.info("Step 4: Sending results to %s...", email)
            send_result_email(email, result)

        # Save result to disk
        save_evaluation_result(result, filename=f"direct_{uid}")

        logger.info(
            "Direct grading complete: %s/%s (%.1f%%)",
            result.marks_scored, result.total_marks, result.score_percentage,
        )

        return result

    except Exception as e:
        logger.exception("Direct grading pipeline failed")
        raise HTTPException(status_code=500, detail=f"Grading failed: {e}")

    finally:
        # Clean up temp files
        pdf_path.unlink(missing_ok=True)
        sheet_path.unlink(missing_ok=True)


# ── Legacy endpoint (uses pre-saved answer key by ID) ───────────────────────

@router.post("/", response_model=EvaluationResult)
async def grade_answer_sheet(
    file: UploadFile = File(..., description="Handwritten answer sheet image"),
    answer_key_id: str = Form(..., description="ID of the answer key to grade against"),
    email: str = Form("", description="Student email for sending results"),
):
    """Grade using a pre-saved answer key ID."""
    answer_key = load_answer_key(answer_key_id)
    if answer_key is None:
        raise HTTPException(
            status_code=404,
            detail=f"Answer key '{answer_key_id}' not found."
        )

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'."
        )

    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File too large. Max: {MAX_UPLOAD_SIZE_MB} MB")

    save_path = UPLOAD_DIR / (file.filename or "upload")
    save_path.write_bytes(content)

    try:
        extracted_text = extract_text_from_image(str(save_path))
        result = evaluate_answers(extracted_text, answer_key)

        result.answer_key_id = answer_key.id
        result.answer_key_title = answer_key.title
        result.image_filename = file.filename or ""
        result.student_email = email
        result.raw_ocr_text = extracted_text

        if email:
            send_result_email(email, result)

        save_evaluation_result(result, filename=Path(file.filename or "result").stem)
        return result

    except Exception as e:
        logger.exception("Grading pipeline failed")
        raise HTTPException(status_code=500, detail=f"Grading failed: {e}")


# ── Results listing ──────────────────────────────────────────────────────────

@router.get("/results")
async def get_all_results():
    """List all past evaluation results."""
    from app.utils.helpers import list_evaluation_results
    return list_evaluation_results()
