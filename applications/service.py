from hashlib import sha256
from pathlib import Path
from psycopg import Connection

from applications import repository
from applications.models import Status
from applications.state_machine import validate


def shortlist(conn: Connection, job_id: int) -> dict:
    with conn.transaction():
        app = repository.discover(conn, job_id)
        if app["status"] == Status.SHORTLISTED:
            return app
        return transition(conn, job_id, Status.SHORTLISTED)


def transition(conn: Connection, job_id: int, target: Status, *, note: str = "",
               confirmed: bool = False, snapshot: dict | None = None,
               pdf: Path | None = None, answers: dict | None = None) -> dict:
    with conn.transaction():
        app = repository.active(conn, job_id)
        validate(Status(app["status"]), target, confirmed)
        path = digest = None
        if target == Status.CV_GENERATED:
            if not snapshot or not pdf or not pdf.is_file():
                raise ValueError("Missing CV snapshot or PDF")
            from cv_engine.models import Profile
            from cv_engine.pdf_validator import verify

            validated = Profile.model_validate(snapshot)
            verify(pdf, validated.contact.email)
            path = str(pdf.resolve())
            digest = sha256(pdf.read_bytes()).hexdigest()
        elif snapshot is not None or pdf is not None:
            raise ValueError("CV data only allowed at generation")
        return repository.update(conn, app["id"], target, note, snapshot, path, digest, answers)
