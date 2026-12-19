from pathlib import Path
import hashlib
from dedup import SeenJobs, unique_report, WINDOW
import os
import psycopg
from psycopg.rows import dict_row
from pgvector.psycopg import register_vector
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError(f"Missing DATABASE_URL! Please check your environment file: {env_path}")


def get_connection():
    conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
    register_vector(conn)
    return conn


def compute_job_hash(title: str, company: str, url: str) -> str:
    raw = f"{title.strip().lower()}|{company.strip().lower()}|{url.strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def insert_jobs(jobs: list[dict]) -> int:
    """Inserts new jobs into PostgreSQL and returns the exact count of newly added records."""
    if not jobs:
        return 0

    query = """
        INSERT INTO jobs (external_hash, title, company, location, url, source, raw_description)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING;
    """
    inserted_count = 0

    with get_connection() as conn:
        with conn.cursor() as cur:
            # Serialize the read/check/insert sequence across simultaneous scans.
            cur.execute("SELECT pg_advisory_xact_lock(402185601)")
            cur.execute("SELECT now() AS stamp")
            stamp = cur.fetchone()["stamp"]
            cur.execute("""
                SELECT company, title, location, source, created_at FROM jobs
                WHERE created_at >= %s ORDER BY created_at DESC
            """, (stamp - WINDOW,))
            seen = SeenJobs()
            for existing in cur:
                seen.duplicate(existing, remember=True)
            for job in sorted(jobs, key=lambda row: len(row["raw_description"]), reverse=True):
                if seen.duplicate(dict(job, created_at=stamp)):
                    continue
                job_hash = compute_job_hash(job["title"], job["company"], job["url"])
                cur.execute(
                    query,
                    (
                        job_hash,
                        job["title"],
                        job["company"],
                        job.get("location", "Remote / Unspecified"),
                        job["url"],
                        job["source"],
                        job["raw_description"],
                    ),
                )
                if cur.rowcount:
                    seen.duplicate(dict(job, created_at=stamp), remember=True)
                    inserted_count += 1
        conn.commit()

    return inserted_count


def get_jobs_to_rank() -> list[dict]:
    """Refresh pending scores while reusing existing vectors."""
    query = """
        SELECT id, title, company, location, raw_description, embedding::real[] AS embedding,
               COALESCE(EXTRACT(EPOCH FROM (now() - created_at)) / 86400, 0)::float8 AS age_days
        FROM jobs
        WHERE reported = FALSE;
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            return cur.fetchall()


def update_job_embeddings(updates: list[tuple]) -> None:
    """Batch updates embeddings and compatibility scores for jobs."""
    if not updates:
        return

    query = """
        UPDATE jobs
        SET embedding = COALESCE(embedding, %s::vector),
            similarity_score = %s,
            is_relevant = (%s >= 0.35)
        WHERE id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            for emb_list, score, job_id in updates:
                cur.execute(query, (emb_list, score, score, job_id))
        conn.commit()

def get_top_unreported_jobs(limit: int = 15, min_score: float = 0.35) -> list[dict]:
    """Fetch the highest-scoring relevant jobs that have not been reported."""
    query = """
        SELECT id, title, company, location, url, source, similarity_score, created_at, reported
        FROM jobs
        WHERE reported OR (is_relevant AND similarity_score >= %s)
        ORDER BY reported DESC, similarity_score DESC, created_at DESC, id DESC;
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (min_score,))
            return unique_report(cur, limit)


def mark_jobs_reported(job_ids: list[int]) -> int:
    """Marks a list of job IDs as reported so they are not repeated in future digests."""
    if not job_ids:
        return 0

    query = """
        UPDATE jobs
        SET reported = TRUE
        WHERE id = ANY(%s);
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (job_ids,))
            updated = cur.rowcount
        conn.commit()
    return updated
