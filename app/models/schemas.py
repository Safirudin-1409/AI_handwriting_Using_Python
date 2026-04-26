"""
Pydantic models / schemas for the grading system.
"""

from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


# ─── Enums ──────────────────────────────────────────────────────────────────

class AnswerType(str, Enum):
    MCQ = "mcq"
    SHORT = "short"
    ESSAY = "essay"


# ─── Answer Key Models ─────────────────────────────────────────────────────

class QuestionItem(BaseModel):
    """A single question in the answer key."""
    question_number: int = Field(..., ge=1, description="Question number")
    question_text: str = Field("", description="Optional question text for context")
    expected_answer: str = Field(..., min_length=1, description="Expected answer")
    marks: float = Field(..., gt=0, description="Maximum marks for this question")
    answer_type: AnswerType = Field(AnswerType.SHORT, description="Type of answer")
    keywords: list[str] = Field(default_factory=list, description="Keywords for partial matching (optional)")


class AnswerKey(BaseModel):
    """Complete answer key for a subject/exam."""
    id: str = Field("", description="Unique identifier (auto-generated)")
    title: str = Field(..., min_length=1, description="Title of the exam/test")
    subject: str = Field("", description="Subject name")
    total_marks: float = Field(0, description="Auto-calculated total marks")
    questions: list[QuestionItem] = Field(default_factory=list, description="List of questions (empty when using raw_text PDF mode)")
    raw_text: str = Field("", description="Raw PDF text of the answer key (used for direct Groq comparison)")

    def model_post_init(self, __context):
        if self.total_marks == 0 and self.questions:
            self.total_marks = sum(q.marks for q in self.questions)


# ─── Evaluation Result Models (n8n-style output) ──────────────────────────

class QuestionEvaluation(BaseModel):
    """Grading result for a single question (matches n8n output format)."""
    question_number: int
    type: str = Field(..., description="mcq or paragraph")
    correct_answer: str
    student_answer: str
    max_marks: float
    marks_awarded: float
    is_correct: bool
    feedback: str


class EvaluationResult(BaseModel):
    """Complete evaluation result matching n8n output structure."""
    total_questions_attempted: int = 0
    mcq_questions: int = 0
    paragraph_questions: int = 0
    correct: int = 0
    wrong: int = 0
    marks_scored: float = 0.0
    total_marks: float = 0.0
    score_percentage: float = 0.0
    performance_summary: str = ""
    results: list[QuestionEvaluation] = Field(default_factory=list)

    # Extra fields for our app
    answer_key_id: str = ""
    answer_key_title: str = ""
    image_filename: str = ""
    student_email: str = ""
    raw_ocr_text: str = ""
