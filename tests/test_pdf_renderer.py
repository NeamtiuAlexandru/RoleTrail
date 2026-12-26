from hashlib import sha256
import pytest
from pypdf import PdfReader, PdfWriter

from config import ROOT
from applications.models import Status
from applications.service import shortlist, transition
from cv_engine.profile_loader import load_profile
from cv_engine.renderer import compile_cv
from cv_engine.pdf_validator import verify, Overflow


def test_page_limit(tmp_path):
    writer = PdfWriter()
    for _ in range(2):
        writer.add_blank_page(width=100, height=100)
    path = tmp_path / "long.pdf"
    writer.write(path)
    with pytest.raises(Overflow):
        verify(path, "example@example.com")


def test_render_and_record(conn, tmp_path):
    shortlist(conn, 1)
    path, profile = compile_cv(load_profile(ROOT / "master_profile.example.yaml"), tmp_path)
    assert len(PdfReader(path).pages) == 1
    app = transition(conn, 1, Status.CV_GENERATED, pdf=path, snapshot=profile.model_dump())
    assert app["cv_sha256"] == sha256(path.read_bytes()).hexdigest()
    assert app["cv_snapshot"] == profile.model_dump()
    transition(conn, 1, Status.READY_TO_APPLY, answers={"test": "yes"})
    with pytest.raises(ValueError):
        transition(conn, 1, Status.APPLIED)
    app = transition(conn, 1, Status.APPLIED, confirmed=True, note="manual")
    assert app["applied_at"] and app["status_history"][-1]["note"] == "manual"
