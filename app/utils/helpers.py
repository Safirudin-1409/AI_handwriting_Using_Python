"""
Utility helpers for the grading system.
"""

import json
import uuid
from pathlib import Path

from app.config import ANSWER_KEYS_DIR, RESULTS_DIR
from app.models.schemas import AnswerKey, EvaluationResult


# ─── Answer Key Persistence ────────────────────────────────────────────────

def save_answer_key(answer_key: AnswerKey) -> AnswerKey:
    """Save an answer key to a JSON file. Generates an ID if missing."""
    if not answer_key.id:
        answer_key.id = uuid.uuid4().hex[:8]
    path = ANSWER_KEYS_DIR / f"{answer_key.id}.json"
    path.write_text(answer_key.model_dump_json(indent=2), encoding="utf-8")
    return answer_key


def load_answer_key(key_id: str) -> AnswerKey | None:
    """Load an answer key by ID."""
    path = ANSWER_KEYS_DIR / f"{key_id}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return AnswerKey(**data)


def list_answer_keys() -> list[dict]:
    """List all saved answer keys (summary info only)."""
    keys = []
    for path in sorted(ANSWER_KEYS_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            keys.append({
                "id": data.get("id", path.stem),
                "title": data.get("title", "Untitled"),
                "subject": data.get("subject", ""),
                "total_marks": data.get("total_marks", 0),
                "question_count": len(data.get("questions", [])),
            })
        except Exception:
            continue
    return keys


def delete_answer_key(key_id: str) -> bool:
    """Delete an answer key by ID."""
    path = ANSWER_KEYS_DIR / f"{key_id}.json"
    if path.exists():
        path.unlink()
        return True
    return False


# ─── Evaluation Result Persistence ─────────────────────────────────────────

def save_evaluation_result(result: EvaluationResult, filename: str = "") -> Path:
    """Save an evaluation result as a JSON file."""
    report_id = uuid.uuid4().hex[:8]
    name = f"{filename}_{report_id}" if filename else report_id
    path = RESULTS_DIR / f"{name}.json"
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return path


def list_evaluation_results() -> list[dict]:
    """List all saved evaluation results (summary info only)."""
    reports = []
    for path in sorted(RESULTS_DIR.glob("*.json"), reverse=True):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            reports.append({
                "filename": path.stem,
                "answer_key_title": data.get("answer_key_title", ""),
                "image_filename": data.get("image_filename", ""),
                "score_percentage": data.get("score_percentage", 0),
                "marks_scored": data.get("marks_scored", 0),
                "total_marks": data.get("total_marks", 0),
                "correct": data.get("correct", 0),
                "wrong": data.get("wrong", 0),
                "student_email": data.get("student_email", ""),
            })
        except Exception:
            continue
    return reports
