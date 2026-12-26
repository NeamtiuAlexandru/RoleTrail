import os
import numpy as np
from psycopg import Connection

from applications.models import Answer, Match
from embeddings import encode
import config  # Load project environment


def save(conn: Connection, approved: Answer) -> int:
    row = conn.execute("""
        INSERT INTO qa_bank(question_text, answer_text, category, embedding)
        VALUES (%s,%s,%s,%s)
        ON CONFLICT(category,question_text) DO UPDATE SET
          answer_text=excluded.answer_text, embedding=excluded.embedding,
          updated_at=now(), is_active=true RETURNING id
    """, (approved.question_text, approved.answer_text, approved.category,
          np.asarray(encode(approved.question_text)))).fetchone()
    return row["id"]


def search(conn: Connection, question: str, category: str) -> list[Match]:
    threshold = float(os.getenv("QA_SIMILARITY_THRESHOLD", "0.88"))
    limit = int(os.getenv("QA_MAX_RESULTS", "3"))
    if not 0 <= threshold <= 1 or limit < 1 or not question.strip():
        raise ValueError("Invalid search configuration or empty question")
    rows = conn.execute("""
        SELECT * FROM (
            SELECT question_text, answer_text, category,
                   1 - (embedding <=> %s) AS similarity
            FROM qa_bank WHERE is_active AND category=%s
        ) AS matches WHERE similarity >= %s
        ORDER BY similarity DESC, question_text LIMIT %s
    """, (np.asarray(encode(question.strip())), category, threshold, limit))
    return [Match.model_validate(row) for row in rows]
