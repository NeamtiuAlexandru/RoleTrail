import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from applications import repository
from applications.models import Status
from applications.service import transition
from config import ROOT
from cv_engine.gap_analyzer import analyze
from cv_engine.profile_loader import load_profile
from cv_engine.renderer import compile_cv
from cv_engine.tailoring import gemini_selection, local_selection
from cv_engine.validator import resolve
from db import get_connection


def analyze_job_gap(job_id: int) -> dict:
    with get_connection() as conn:
        job = repository.job(conn, job_id)
    return analyze(job, load_profile())


def generate_tailored_cv(job_id: int, *, local: bool = False, preview: bool = False) -> dict:
    with get_connection() as conn:
        job = repository.job(conn, job_id)
        if not preview:
            app = repository.active(conn, job_id)
            if app["status"] != Status.SHORTLISTED:
                raise ValueError("Shortlist this job before CV generation")

    profile = load_profile()
    gap = analyze(job, profile)
    selection = local_selection(profile, gap) if local else gemini_selection(job, profile, gap)
    selected = resolve(profile, selection)
    folder = (ROOT / os.getenv("CV_OUTPUT_DIR", "output/cvs")).resolve()
    if preview:
        folder = folder / "previews"
    folder.mkdir(exist_ok=True, parents=True)
    slug = re.sub("[^a-z0-9]+", "_", job["company"].lower()).strip("_")[:80] or "company"
    dest = folder / f"{job_id}_{slug}.pdf"
    with TemporaryDirectory(dir=folder) as temp:
        path, final = compile_cv(selected, Path(temp))
        if preview:
            path.replace(dest)
        else:
            published = False
            try:
                with get_connection() as conn:
                    locked = repository.active(conn, job_id)
                    if locked["id"] != app["id"] or locked["status"] != Status.SHORTLISTED:
                        raise ValueError("Application changed during generation")
                    if dest.exists():
                        raise FileExistsError(dest)
                    path.replace(dest)
                    published = True
                    transition(conn, job_id, Status.CV_GENERATED,
                               snapshot=final.model_dump(), pdf=dest)
            except Exception:
                if published:
                    dest.unlink(missing_ok=True)
                raise
    return {"path": str(dest), "gap": gap, "projects": list(final.projects),
            "omitted_projects": sorted(profile.projects.keys() - final.projects.keys()),
            "skills": final.skills, "preview": preview}
