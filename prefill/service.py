from hashlib import sha256
from pathlib import Path
from playwright.sync_api import sync_playwright
from applications import repository, qa_bank
from applications.models import Status
from applications.service import transition
from config import ROOT
from cv_engine.models import Profile
from db import get_connection
from prefill.adapters import portal
from prefill.browser import fill
from prefill.rate_limiter import reserve
from prefill.resolver import resolve


def prefill_application(job_id: int) -> dict:
    """Open a visible form. Review manually and close the browser when finished."""
    with get_connection() as conn:
        job = repository.job(conn, job_id)
        app = repository.active(conn, job_id)
    if app["status"] not in (Status.CV_GENERATED, Status.READY_TO_APPLY):
        raise ValueError("A generated CV is required")
    pdf = Path(app["cv_pdf_path"])
    if sha256(pdf.read_bytes()).hexdigest() != app["cv_sha256"]:
        raise ValueError("CV integrity check failed")
    profile = Profile.model_validate(app["cv_snapshot"])
    adapter = portal(job["url"])
    url = adapter.destination(job["url"])
    reserve(ROOT / "output" / "limits")

    def lookup(question: str, category: str) -> list:
        with get_connection() as db:
            return qa_bank.search(db, question, category)

    with sync_playwright() as pw:
        browser = pw.chromium.launch_persistent_context(
            str(ROOT / "output" / "browser"), headless=False, accept_downloads=False)
        try:
            page = browser.pages[0] if browser.pages else browser.new_page()
            page.set_default_timeout(4000)
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            form = adapter.form(page)
            def check_origin() -> None:
                if page.url.split("?")[0].split("#")[0].rstrip("/") != url.split("?")[0].split("#")[0].rstrip("/"):
                    raise ValueError("Portal changed destination")
            check_origin()
            answers = fill(form, pdf, lambda f: resolve(f, profile, job, lookup), check_origin)
            check_origin()
            with get_connection() as conn:
                current = repository.active(conn, job_id)
                if current["id"] != app["id"] or current["cv_sha256"] != app["cv_sha256"]:
                    raise ValueError("Application changed while prefilling")
                if current["status"] == Status.CV_GENERATED:
                    transition(conn, job_id, Status.READY_TO_APPLY, answers=answers)
                elif current["status"] == Status.READY_TO_APPLY:
                    repository.update(conn, current["id"], Status.READY_TO_APPLY,
                                      "", None, None, None, answers)
                else:
                    raise ValueError("Application already submitted")
            page.evaluate("""() => {
                const b=document.createElement('div');
                b.textContent='Review all fields. Gold = AI draft. Submit manually if ready. Close this tab when done.';
                b.style.cssText='position:fixed;bottom:0;left:0;background:#17334b;color:white;padding:10px;z-index:2147483647;pointer-events:none';
                document.body.append(b);
            }""")
            page.bring_to_front()
            page.wait_for_event("close", timeout=0)
        finally:
            browser.close()
    return {"job_id": job_id, "status": "READY_TO_APPLY",
            "message": "Confirm manual submission separately if submitted."}
