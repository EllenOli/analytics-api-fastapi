"""Student Analytics API — portfolio edition.

A small, self-contained FastAPI service that exposes analytical data about
students: search, per-student detail, attendance summary and a dropout-risk
score. It ships with synthetic data so it runs out of the box.

Auth: Bearer token via the `Authorization` header (disabled if API_TOKEN unset).
"""
from __future__ import annotations

import os

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer

from .db import fetch, make_engine

load_dotenv()

API_TOKEN = os.getenv("API_TOKEN", "")
CORS_ALLOWED_ORIGINS = [
    o.strip() for o in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()
]

security = HTTPBearer(auto_error=False)
engine = make_engine()

app = FastAPI(
    title="Student Analytics API",
    version="1.0.0",
    description="Analytical endpoints over student enrollment, attendance and dropout risk.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS or ["*"],
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["Authorization", "Content-Type"],
)


def require_auth(request: Request, credentials=Security(security)):
    """Validate the Bearer token. No-op when API_TOKEN is not configured."""
    if not API_TOKEN:
        return
    if credentials is None or credentials.credentials != API_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/health", tags=["Meta"])
def health():
    return {"status": "ok"}


@app.get("/students/search", tags=["Students"])
def search_students(q: str, _=Depends(require_auth)):
    """Search students by (partial) name."""
    q = q.strip()
    if not q:
        raise HTTPException(400, "query parameter 'q' cannot be empty")
    sql = """
        SELECT student_id, name, course, enrolled_at
        FROM students
        WHERE LOWER(name) LIKE LOWER(:q)
        ORDER BY name
        LIMIT 20
    """
    return fetch(engine, sql, {"q": f"%{q}%"})


@app.get("/students/{student_id}", tags=["Students"])
def student_detail(student_id: int, _=Depends(require_auth)):
    """Full profile for a single student."""
    rows = fetch(
        engine,
        "SELECT student_id, name, course, enrolled_at FROM students WHERE student_id = :sid",
        {"sid": student_id},
    )
    if not rows:
        raise HTTPException(404, "student not found")
    return rows[0]


@app.get("/students/{student_id}/attendance", tags=["Students"])
def student_attendance(student_id: int, _=Depends(require_auth)):
    """Attendance summary: attended vs. total sessions and absence rate."""
    sql = """
        SELECT
            COUNT(*)                                        AS total_sessions,
            SUM(CASE WHEN attended = 1 THEN 1 ELSE 0 END)   AS attended,
            SUM(CASE WHEN attended = 0 THEN 1 ELSE 0 END)   AS absences
        FROM attendance
        WHERE student_id = :sid
    """
    rows = fetch(engine, sql, {"sid": student_id})
    row = rows[0] if rows else {"total_sessions": 0, "attended": 0, "absences": 0}
    total = row["total_sessions"] or 0
    row["absence_rate"] = round((row["absences"] or 0) / total, 3) if total else None
    return row


@app.get("/risk/score/{student_id}", tags=["Risk"])
def risk_score(student_id: int, _=Depends(require_auth)):
    """Dropout-risk score for a single student (see scripts/seed_data.py)."""
    rows = fetch(
        engine,
        """
        SELECT student_id, risk_score, risk_level, main_driver, computed_at
        FROM risk_scores
        WHERE student_id = :sid
        """,
        {"sid": student_id},
    )
    if not rows:
        raise HTTPException(404, "no score computed for this student")
    return rows[0]


@app.get("/risk/ranking", tags=["Risk"])
def risk_ranking(limit: int = 20, _=Depends(require_auth)):
    """Students ordered by dropout risk (highest first)."""
    sql = """
        SELECT s.student_id, s.name, r.risk_score, r.risk_level, r.main_driver
        FROM risk_scores r
        JOIN students s ON s.student_id = r.student_id
        ORDER BY r.risk_score DESC
        LIMIT :limit
    """
    return fetch(engine, sql, {"limit": max(1, min(limit, 100))})
