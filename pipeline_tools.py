from applications.models import Answer, Status
from applications import repository, qa_bank
from applications.service import transition
from db import get_connection


def update_application_status(job_id: int, status: str, notes: str = "",
                              confirmed: bool = False,
                              approved_answers: list[Answer] | None = None) -> dict:
    """Shortlist or record a manual outcome. APPLIED requires explicit user confirmation."""
    target = Status(status.upper())
    if target in (Status.CV_GENERATED, Status.READY_TO_APPLY):
        raise ValueError("Use generation and browser tools for this transition")
    if approved_answers and target != Status.APPLIED:
        raise ValueError("Only save approved answers after confirmed submission")
    with get_connection() as conn:
        if target in (Status.DISCOVERED, Status.SHORTLISTED):
            app = repository.discover(conn, job_id)
        if target != Status.DISCOVERED:
            app = transition(conn, job_id, target, note=notes, confirmed=confirmed)
        ids = [qa_bank.save(conn, a) for a in approved_answers or []]
    return {"job_id": job_id, "status": app["status"], "approved_answer_ids": ids}
