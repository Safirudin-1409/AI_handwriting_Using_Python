"""
FastAPI application entry point for the AI Handwriting Evaluation System.
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import answer_key, grading

# ─── Logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(name)-30s │ %(levelname)-7s │ %(message)s",
    datefmt="%H:%M:%S",
)

app = FastAPI(
    title="AI Handwriting Evaluation System",
    description=(
        "Upload handwritten answer sheets, extract text via Mistral Vision OCR, "
        "grade them using Groq LLM, and send results via Gmail."
    ),
    version="2.0.0",
)

# ─── CORS (allow React dev server) ──────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ────────────────────────────────────────────────────────────────
app.include_router(answer_key.router)
app.include_router(grading.router)


@app.get("/")
async def root():
    return {
        "message": "AI Handwriting Evaluation System",
        "docs": "/docs",
        "endpoints": {
            "answer_keys": "GET /api/answer-keys/",
            "grade": "POST /api/grade/",
            "results": "GET /api/grade/results",
        },
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
