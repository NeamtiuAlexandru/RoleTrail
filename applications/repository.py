import json
from psycopg import Connection
from psycopg.types.json import Jsonb
from dedup import identity
from applications.models import Status


def job(conn: Connection, job_id: int) -> dict:
    row = conn.execute("SELECT * FROM jobs WHERE id=%s", (job_id,)).fetchone()
    if not row:
        raise LookupError(f"Unknown job {job_id}")
    return row


def active(conn: Connection, job_id: int) -> dict:
    row = conn.execute("""
        SELECT * FROM applications WHERE job_id=%s AND status <> 'REJECTED' FOR UPDATE
    """, (job_id,)).fetchone()
    if not row:
        raise LookupError("No active application")
    return row


def discover(conn: Connection, job_id: int) -> dict:
    key = json.dumps(identity(job(conn, job_id)) or ["job", job_id])
    conn.execute("""
        INSERT INTO applications(job_id,application_key) VALUES (%s,%s)
        ON CONFLICT(job_id) WHERE status <> 'REJECTED' DO NOTHING
    """, (job_id, key))
    return active(conn, job_id)


def update(conn: Connection, app_id: int, target: Status, note: str,
           snapshot: dict | None, path: str | None, digest: str | None,
           answers: dict | None) -> dict:
    conn.execute("SELECT set_config('jobsearch.note', %s, true)", (note,))
    row = conn.execute("""
        UPDATE applications SET status=%s,
            cv_snapshot=coalesce(%s,cv_snapshot), cv_pdf_path=coalesce(%s,cv_pdf_path),
            cv_sha256=coalesce(%s,cv_sha256), form_answers=coalesce(%s,form_answers)
        WHERE id=%s RETURNING *
    """, (target.value, Jsonb(snapshot) if snapshot else None, path, digest,
          Jsonb(answers) if answers is not None else None, app_id)).fetchone()
    conn.execute("SELECT set_config('jobsearch.note', '', true)")
    return row
