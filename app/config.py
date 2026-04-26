"""
Application configuration and settings.
"""

import logging
import os
from pathlib import Path
from dotenv import load_dotenv

# ─── Directories ────────────────────────────────────────────────────────────
# BASE_DIR must be defined BEFORE load_dotenv() so we can pass an explicit
# path to the .env file — this makes it work regardless of CWD.
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
ANSWER_KEYS_DIR = BASE_DIR / "answer_keys"
RESULTS_DIR = BASE_DIR / "results"

# Load .env using an absolute path (never relies on CWD)
_env_path = BASE_DIR / ".env"
load_dotenv(_env_path)

# Create directories if they don't exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ANSWER_KEYS_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# ─── Mistral Cloud API (Vision OCR) ────────────────────────────────────────
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")

# ─── Groq API (LLM Grading) ───────────────────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"

# ─── Gmail SMTP ─────────────────────────────────────────────────────────────
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")

# ─── Allowed Upload Extensions ──────────────────────────────────────────────
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}   # answer sheets
ALLOWED_ANSWER_KEY_EXTENSIONS = {".pdf"}                                      # answer key PDFs
MAX_UPLOAD_SIZE_MB = 10

# ─── Startup Check ──────────────────────────────────────────────────────────
logger = logging.getLogger(__name__)
logger.info("Configuration loaded.")
if not MISTRAL_API_KEY or "your_mistral" in MISTRAL_API_KEY:
    logger.warning("⚠️ MISTRAL_API_KEY is missing or invalid in .env")
else:
    logger.info("✅ MISTRAL_API_KEY found")

if not GROQ_API_KEY or "your_groq" in GROQ_API_KEY:
    logger.warning("⚠️ GROQ_API_KEY is missing or invalid in .env")
else:
    logger.info("✅ GROQ_API_KEY found")
