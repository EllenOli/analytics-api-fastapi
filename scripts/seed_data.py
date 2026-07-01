"""Seed the local SQLite database with synthetic data.

Generates fake students, attendance records and a simple dropout-risk score.
No real data is used. Run once before starting the API:

    python scripts/seed_data.py
"""
from __future__ import annotations

import os
import random
from datetime import datetime, timedelta

from faker import Faker
from sqlalchemy import create_engine, text

fake = Faker("pt_BR")
Faker.seed(42)
random.seed(42)

N_STUDENTS = 200
SESSIONS_PER_STUDENT = 20
COURSES = ["Data Analytics", "Agribusiness Mgmt", "Livestock", "Agronomy", "Finance"]
DRIVERS = ["engagement", "academic", "financial", "attendance"]

DDL = """
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS attendance;
DROP TABLE IF EXISTS risk_scores;

CREATE TABLE students (
    student_id  INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    course      TEXT NOT NULL,
    enrolled_at TEXT NOT NULL
);

CREATE TABLE attendance (
    student_id  INTEGER NOT NULL,
    session_date TEXT NOT NULL,
    attended    INTEGER NOT NULL
);

CREATE TABLE risk_scores (
    student_id  INTEGER PRIMARY KEY,
    risk_score  REAL NOT NULL,
    risk_level  TEXT NOT NULL,
    main_driver TEXT NOT NULL,
    computed_at TEXT NOT NULL
);
"""


def risk_level(score: float) -> str:
    if score >= 0.66:
        return "high"
    if score >= 0.33:
        return "medium"
    return "low"


def main() -> None:
    db_path = os.getenv("SQLITE_PATH", "analytics.db")
    engine = create_engine(f"sqlite:///{db_path}")
    with engine.begin() as conn:
        for stmt in DDL.strip().split(";"):
            if stmt.strip():
                conn.execute(text(stmt))

        now = datetime.utcnow()
        for sid in range(1, N_STUDENTS + 1):
            conn.execute(
                text(
                    "INSERT INTO students VALUES (:id, :name, :course, :enrolled)"
                ),
                {
                    "id": sid,
                    "name": fake.name(),
                    "course": random.choice(COURSES),
                    "enrolled": (now - timedelta(days=random.randint(30, 600))).date().isoformat(),
                },
            )

            absences = 0
            for i in range(SESSIONS_PER_STUDENT):
                attended = 1 if random.random() > 0.25 else 0
                absences += 1 - attended
                conn.execute(
                    text("INSERT INTO attendance VALUES (:id, :d, :a)"),
                    {
                        "id": sid,
                        "d": (now - timedelta(days=i * 7)).date().isoformat(),
                        "a": attended,
                    },
                )

            # Toy score: mostly driven by absence rate, plus noise.
            absence_rate = absences / SESSIONS_PER_STUDENT
            score = round(min(1.0, absence_rate * 0.8 + random.random() * 0.2), 3)
            conn.execute(
                text(
                    "INSERT INTO risk_scores VALUES (:id, :s, :lvl, :drv, :ts)"
                ),
                {
                    "id": sid,
                    "s": score,
                    "lvl": risk_level(score),
                    "drv": random.choice(DRIVERS),
                    "ts": now.isoformat(timespec="seconds"),
                },
            )

    print(f"Seeded {N_STUDENTS} students into {db_path}")


if __name__ == "__main__":
    main()
