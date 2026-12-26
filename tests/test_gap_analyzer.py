from pgvector import Vector
from config import ROOT
from cv_engine.profile_loader import load_profile
from cv_engine.gap_analyzer import analyze


def test_gap(monkeypatch):
    monkeypatch.setattr("cv_engine.gap_analyzer.encode", lambda _: [1, 0])
    result = analyze({"title": "Python", "raw_description": "Azure\nPreferred: AWS",
                      "embedding": Vector([1, 0])},
                     load_profile(ROOT / "master_profile.example.yaml"))
    assert result["semantic_score"] == 1
    assert result["matched_skills"] == ["python"]
    assert result["missing_preferred_skills"] == ["aws"]
    assert result["missing_required_skills"] == ["azure"]
