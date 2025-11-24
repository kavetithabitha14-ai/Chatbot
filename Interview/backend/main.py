from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel
from typing import Optional, List
from pathlib import Path
import os

from dotenv import load_dotenv
from pathlib import Path

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

from backend.question_store import QuestionStore
from backend.llm_utils import LLMUtils


app = FastAPI(title="Math Question Refinement Bot")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
DATA_PATH = ROOT_DIR / "question.json"
FRONTEND_DIR = ROOT_DIR / "frontend"

if not DATA_PATH.exists():
    raise RuntimeError(f"question.json not found at {DATA_PATH}")

question_store = QuestionStore(str(DATA_PATH))
llm_utils = LLMUtils()


class SubmitQuestionRequest(BaseModel):
    text: str


class RefineRequest(BaseModel):
    question: str
    last_refinement: Optional[str] = ""


class SimilarQuestionItem(BaseModel):
    id: int
    question: str
    domain: str
    subdomain: str
    complexity: str
    similarity_score: float


class SimilarQuestionResponse(BaseModel):
    similar_questions: List[SimilarQuestionItem]


@app.post("/validate")
def validate(request: SubmitQuestionRequest):
    try:
        valid, explanation = llm_utils.validate_question(request.text)
        return {"valid": valid, "explanation": explanation}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM validate failed: {e}")


@app.post("/refine")
def refine(request: RefineRequest):
    try:
        refined = llm_utils.refine_question(
            request.question, request.last_refinement or ""
        )
        return {"refined": refined}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM refine failed: {e}")


@app.post("/similar", response_model=SimilarQuestionResponse)
def similar(
    request: SubmitQuestionRequest,
    threshold: float = Query(0.75, ge=0.0, le=1.0),
    top_k: int = Query(5, ge=1, le=20),
):
    try:
        results = question_store.find_similar(request.text, top_k=top_k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Similarity search failed: {e}")

    filtered = [
        SimilarQuestionItem(
            id=q["id"],
            question=q["question"],
            domain=q.get("domain", ""),
            subdomain=q.get("subdomain", ""),
            complexity=q.get("complexity", ""),
            similarity_score=score,
        )
        for (q, score) in results
        if score >= threshold
    ]

    return {"similar_questions": filtered}


@app.get("/health")
def health():
    return {"status": "ok"}


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/", response_class=HTMLResponse)
    def root():
        index = FRONTEND_DIR / "index.html"
        if index.exists():
            return index.read_text()
        return RedirectResponse("/docs")

    @app.get("/favicon.ico")
    def favicon():
        f = FRONTEND_DIR / "favicon.ico"
        if f.exists():
            return FileResponse(str(f))
        return HTMLResponse(status_code=204)
else:
    @app.get("/", response_class=HTMLResponse)
    def root_redirect():
        return RedirectResponse("/docs")
