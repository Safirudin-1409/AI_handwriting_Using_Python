"""
Gmail SMTP email service.
Sends beautifully formatted HTML result emails to students.
Uses the exact HTML template from the n8n workflow.
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.config import GMAIL_ADDRESS, GMAIL_APP_PASSWORD
from app.models.schemas import EvaluationResult

logger = logging.getLogger(__name__)


# ─── HTML Email Template (from n8n flow) ───────────────────────────────────

EMAIL_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ background: #f4f4f0; font-family: 'Segoe UI', Arial, sans-serif; padding: 40px 16px; }}
    .wrapper {{ max-width: 520px; margin: 0 auto; }}
    .card {{ background: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 2px 12px rgba(0,0,0,0.08); }}

    .header {{ background: #1a1a1e; padding: 36px 32px; text-align: center; }}
    .header-badge {{ display: inline-block; background: rgba(200,169,110,0.15); color: #c8a96e; font-size: 11px; letter-spacing: 0.1em; text-transform: uppercase; padding: 6px 16px; border-radius: 100px; border: 1px solid rgba(200,169,110,0.3); margin-bottom: 16px; }}
    .header h1 {{ color: #f0ede8; font-size: 24px; font-weight: 600; margin-bottom: 6px; }}
    .header p {{ color: #7a7872; font-size: 14px; }}

    .score-banner {{ background: #f9f7f2; border-bottom: 1px solid #eeebe4; padding: 36px 32px; text-align: center; }}
    .score-number {{ font-size: 64px; font-weight: 700; color: #1a1a1e; line-height: 1; }}
    .score-number span {{ font-size: 32px; color: #9a9890; font-weight: 400; }}
    .score-pct {{ font-size: 20px; color: #c8a96e; font-weight: 600; margin-top: 10px; }}
    .score-label {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.1em; color: #b0ada8; margin-top: 6px; }}

    .metrics {{ display: grid; grid-template-columns: repeat(3, 1fr); border-bottom: 1px solid #eeebe4; }}
    .metric {{ padding: 20px 12px; text-align: center; border-right: 1px solid #eeebe4; }}
    .metric:last-child {{ border-right: none; }}
    .metric-value {{ font-size: 26px; font-weight: 700; color: #1a1a1e; }}
    .metric-value.green {{ color: #1d9e75; }}
    .metric-value.red {{ color: #d85a30; }}
    .metric-label {{ font-size: 10px; text-transform: uppercase; letter-spacing: 0.08em; color: #9a9890; margin-top: 4px; }}

    .body {{ padding: 32px; }}

    .section-title {{ font-size: 10px; text-transform: uppercase; letter-spacing: 0.12em; color: #b0ada8; font-weight: 600; margin-bottom: 12px; }}

    .summary-box {{ background: #f9f7f2; border-left: 3px solid #c8a96e; border-radius: 0 10px 10px 0; padding: 18px 20px; margin-bottom: 28px; }}
    .summary-box p {{ font-size: 14px; color: #3a3835; line-height: 1.8; }}

    .tip-box {{ background: #f0f7ff; border-left: 3px solid #378ADD; border-radius: 0 10px 10px 0; padding: 18px 20px; }}
    .tip-box p {{ font-size: 14px; color: #1a3a55; line-height: 1.8; }}
    .tip-title {{ font-size: 10px; text-transform: uppercase; letter-spacing: 0.12em; color: #378ADD; font-weight: 600; margin-bottom: 10px; }}

    .footer {{ background: #f9f7f2; padding: 24px 32px; text-align: center; border-top: 1px solid #eeebe4; }}
    .footer p {{ font-size: 12px; color: #b0ada8; line-height: 1.7; }}
    .footer strong {{ color: #7a7872; }}
  </style>
</head>
<body>
  <div class="wrapper">
    <div class="card">

      <!-- Header -->
      <div class="header">
        <div class="header-badge">Exam Results</div>
        <h1>Your Results Are Ready</h1>
        <p>Here is how you performed on your exam</p>
      </div>

      <!-- Score Banner -->
      <div class="score-banner">
        <div class="score-number">
          {marks_scored}<span>/{total_marks}</span>
        </div>
        <div class="score-pct">{score_percentage}%</div>
        <div class="score-label">Final Score</div>
      </div>

      <!-- Metrics -->
      <div class="metrics">
        <div class="metric">
          <div class="metric-value">{total_questions_attempted}</div>
          <div class="metric-label">Attempted</div>
        </div>
        <div class="metric">
          <div class="metric-value green">{correct}</div>
          <div class="metric-label">Correct</div>
        </div>
        <div class="metric">
          <div class="metric-value red">{wrong}</div>
          <div class="metric-label">Wrong</div>
        </div>
      </div>

      <!-- Body -->
      <div class="body">

        <!-- Performance Summary -->
        <div class="section-title">Performance Summary</div>
        <div class="summary-box">
          <p>{performance_summary}</p>
        </div>

        <!-- Tip for Improvement -->
        <div class="tip-title">How to Improve</div>
        <div class="tip-box">
          <p>{first_feedback}</p>
        </div>

      </div>

      <!-- Footer -->
      <div class="footer">
        <p>
          This result was automatically generated by the <strong>AI Exam Grader</strong>.<br>
          Keep practicing and you will keep improving. Good luck!
        </p>
      </div>

    </div>
  </div>
</body>
</html>"""


def send_result_email(recipient_email: str, result: EvaluationResult) -> bool:
    """
    Send the grading result as a beautiful HTML email via Gmail SMTP.

    Args:
        recipient_email: The student's email address.
        result: The evaluation result to include in the email.

    Returns:
        True if email sent successfully, False otherwise.
    """
    if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
        logger.warning(
            "Gmail credentials not configured. Skipping email. "
            "Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD in .env"
        )
        return False

    try:
        # Build the HTML body
        first_feedback = ""
        if result.results:
            first_feedback = result.results[0].feedback

        html_body = EMAIL_TEMPLATE.format(
            marks_scored=int(result.marks_scored),
            total_marks=int(result.total_marks),
            score_percentage=round(result.score_percentage, 1),
            total_questions_attempted=result.total_questions_attempted,
            correct=result.correct,
            wrong=result.wrong,
            performance_summary=result.performance_summary,
            first_feedback=first_feedback,
        )

        # Build the email
        msg = MIMEMultipart("alternative")
        msg["Subject"] = (
            f"Your Exam Results Are Here — "
            f"{int(result.marks_scored)}/{int(result.total_marks)} "
            f"({round(result.score_percentage, 1)}%)"
        )
        msg["From"] = GMAIL_ADDRESS
        msg["To"] = recipient_email

        msg.attach(MIMEText(html_body, "html"))

        # Send via Gmail SMTP
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.send_message(msg)

        logger.info("Result email sent to %s", recipient_email)
        return True

    except Exception as e:
        logger.error("Failed to send email to %s: %s", recipient_email, e)
        return False
