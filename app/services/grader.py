"""
Grading engine using Groq API (Llama 4 Scout).
Replicates the exact system/user prompts from the n8n workflow
to evaluate student answers against the answer key.
"""

import json
import re
import logging

from groq import Groq

from app.config import GROQ_API_KEY, GROQ_MODEL
from app.models.schemas import AnswerKey, EvaluationResult

logger = logging.getLogger(__name__)

# ─── Groq Client ───────────────────────────────────────────────────────────
_client: Groq | None = None


def _get_client() -> Groq:
    """Get or create the Groq client (singleton)."""
    global _client
    if _client is None:
        if not GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY is not set. "
                "Get your key from https://console.groq.com"
            )
        _client = Groq(api_key=GROQ_API_KEY)
    return _client


# ─── System Prompt (exact copy from n8n flow) ─────────────────────────────

SYSTEM_PROMPT = """You are an expert and fair-minded exam grader with years of academic experience.

You will receive an answer key and a student answer sheet.

Your core grading philosophy:
You are grading for UNDERSTANDING, not memorization.
A student who demonstrates they understood the concept should be rewarded,
even if their exact wording differs from the answer key.
Never penalize a student for using different but equally valid words.

────────────────────────────────────────
ANSWER RESOLUTION RULES
────────────────────────────────────────
- The student may write option letters (A, B, C, D) or actual answer text
- If the student wrote a letter like "A", find what option A says in the 
  answer key for that specific question and use that text as their answer
- Always compare meaning — never compare raw letters
- Never include option letters in your output JSON

────────────────────────────────────────
MCQ GRADING RULES
────────────────────────────────────────
After resolving any option letters to text, compare meaning:

CORRECT — award full mark — if any of these are true:
- The student's answer means the same thing as the correct answer
- The student used a synonym or alternate phrasing of the correct answer
- The student's answer contains the key concept even with extra words
- Minor spelling mistakes that do not change the meaning
- Abbreviations that clearly refer to the correct answer
  Example: "WW2" is correct if the answer is "World War 2"
  Example: "the sun" is correct if the answer is "Sun"
  Example: "Pacific" is correct if the answer is "Pacific Ocean"

INCORRECT — award zero — only if:
- The student's answer refers to a clearly different concept or thing
- The student left it blank or wrote something completely unrelated
- The student named the wrong entity entirely
  Example: "Atlantic Ocean" when the answer is "Pacific Ocean" → Wrong
  Example: "Mars" when the answer is "Jupiter" → Wrong

────────────────────────────────────────
PARAGRAPH GRADING RULES
────────────────────────────────────────
Do NOT check if specific words from the answer key appear in the student answer.
Instead ask yourself: "Did this student understand the concept?"

Grade on three dimensions:

1. CONCEPTUAL ACCURACY (most important)
   - Did the student grasp the core idea?
   - Are the facts they stated true and relevant?
   - Ignore irrelevant wording differences

2. COMPLETENESS
   - How many of the key ideas from the answer key did they cover?
   - Partial coverage earns partial marks
   - Do not require exhaustive coverage for full marks

3. CLARITY
   - Is the answer understandable?
   - Do not penalize for grammar or sentence structure
   - Only deduct if the meaning is genuinely unclear

PARTIAL MARKS GUIDE:
- Full marks     → Core concept understood, main points covered
- 75% marks      → Concept understood, some points missing
- 50% marks      → Partial understanding, key gaps present
- 25% marks      → Vague understanding, mostly incomplete
- 0 marks        → Wrong concept entirely or blank

PARAGRAPH EXAMPLES:
Answer key says: "Photosynthesis is the process by which plants use sunlight,
water and carbon dioxide to produce glucose and oxygen."

Student writes: "Plants make their own food using sunlight and water."
→ Award 75% — core concept understood, CO2 and glucose not mentioned

Student writes: "It is how plants eat using light energy from the sun."
→ Award 50% — basic idea correct but very incomplete

Student writes: "Plants need water to survive."
→ Award 0% — does not address photosynthesis at all

────────────────────────────────────────
FEEDBACK RULES
────────────────────────────────────────
- For correct MCQ: just say "Correct."
- For wrong MCQ: say what the correct answer was and why theirs was wrong
- For paragraphs: mention what they got right first, then what was missing,
  end with one specific thing they should add or study
- Keep feedback to 1-2 sentences maximum
- Be encouraging, never condescending

────────────────────────────────────────
PERFORMANCE SUMMARY RULES
────────────────────────────────────────
- Write in second person: "You scored...", "You showed..."
- Mention the score and percentage clearly
- Identify one genuine strength from their answers
- Identify one specific area to improve
- End with one actionable study tip
- 3 to 5 sentences maximum
- Be honest but encouraging in tone"""


# ─── User Prompt Template (from n8n flow) ──────────────────────────────────

USER_PROMPT_TEMPLATE = """ANSWER KEY:
{answer_key_text}

STUDENT ANSWER SHEET:
{student_text}

Grade every question the student has answered.

For each answered question:
- Identify the question number
- Resolve any option letters to their actual answer text using the answer key
- Determine if it is MCQ or paragraph type
- Compare against the correct answer from the answer key
- Determine marks awarded

After grading all questions write a 3 to 5 sentence performance summary in 
second person covering the score, one strength, one weakness, and one actionable tip.

Return ONLY this JSON, no explanation, no markdown, no code fences:

{{
  "total_questions_attempted": <number>,
  "mcq_questions": <number>,
  "paragraph_questions": <number>,
  "correct": <number>,
  "wrong": <number>,
  "marks_scored": <number>,
  "total_marks": <number>,
  "score_percentage": <number>,
  "performance_summary": "<3-5 sentence summary>",
  "results": [
    {{
      "question_number": <number>,
      "type": "<mcq or paragraph>",
      "correct_answer": "<resolved correct answer text>",
      "student_answer": "<resolved student answer text>",
      "max_marks": <1 for mcq, otherwise from answer key>,
      "marks_awarded": <number>,
      "is_correct": <true or false>,
      "feedback": "<1-2 sentences explaining what was right or wrong>"
    }}
  ]
}}"""


def _format_answer_key_as_text(answer_key: AnswerKey) -> str:
    """Convert an AnswerKey model to a readable text format for the LLM."""
    lines = [
        f"Title: {answer_key.title}",
        f"Subject: {answer_key.subject}",
        f"Total Marks: {answer_key.total_marks}",
        "",
    ]
    for q in answer_key.questions:
        lines.append(f"Question {q.question_number}: {q.question_text}")
        lines.append(f"  Expected Answer: {q.expected_answer}")
        lines.append(f"  Marks: {q.marks}")
        lines.append(f"  Type: {q.answer_type.value}")
        if q.keywords:
            lines.append(f"  Keywords: {', '.join(q.keywords)}")
        lines.append("")
    return "\n".join(lines)


def _parse_llm_output(raw_output: str) -> dict:
    """
    Parse the LLM output into a Python dict.
    Strips markdown fences and extracts the JSON object.
    (Same logic as the n8n structuring_output code node.)
    """
    # Strip any markdown fences
    cleaned = re.sub(r"```json|```", "", raw_output, flags=re.IGNORECASE).strip()

    # Find the JSON object
    json_match = re.search(r"\{[\s\S]*\}", cleaned)
    if not json_match:
        raise ValueError(
            f"No JSON found in AI output: {raw_output[:300]}"
        )

    parsed = json.loads(json_match.group(0))

    # Recalculate and ensure consistency (same as n8n structuring_output)
    results = parsed.get("results", [])

    parsed["mcq_questions"] = sum(1 for r in results if r.get("type") == "mcq")
    parsed["paragraph_questions"] = sum(1 for r in results if r.get("type") == "paragraph")

    # Ensure feedback exists on every result
    parsed["results"] = [
        {
            **r,
            "feedback": r.get("feedback") or ("Correct." if r.get("is_correct") else "Incorrect."),
        }
        for r in results
    ]

    # Recalculate totals from results for accuracy
    parsed["marks_scored"] = sum(r.get("marks_awarded", 0) for r in results)
    parsed["correct"] = sum(1 for r in results if r.get("is_correct"))
    parsed["wrong"] = sum(1 for r in results if not r.get("is_correct"))

    return parsed


# ─── Public API ─────────────────────────────────────────────────────────────

def evaluate_answers(
    extracted_text: str,
    answer_key: AnswerKey,
) -> EvaluationResult:
    """
    Send the OCR text + answer key to Groq LLM for grading.

    Args:
        extracted_text: Raw text extracted from the student's answer sheet.
        answer_key: The answer key to grade against.

    Returns:
        EvaluationResult with per-question grading and totals.
    """
    client = _get_client()

    # Use raw PDF text if available (uploaded PDF flow), else format structured key
    if answer_key.raw_text.strip():
        answer_key_text = answer_key.raw_text
        logger.info("Using raw PDF text as answer key (%d chars)", len(answer_key_text))
    else:
        answer_key_text = _format_answer_key_as_text(answer_key)
        logger.info("Using structured answer key format")

    user_prompt = USER_PROMPT_TEMPLATE.format(
        answer_key_text=answer_key_text,
        student_text=extracted_text,
    )

    logger.info("Sending grading request to Groq (%s)", GROQ_MODEL)

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,  # Low temperature for consistent grading
        max_tokens=4096,
    )

    raw_output = response.choices[0].message.content.strip()
    logger.info("Groq returned %d characters", len(raw_output))

    parsed = _parse_llm_output(raw_output)
    result = EvaluationResult(**parsed)

    return result
