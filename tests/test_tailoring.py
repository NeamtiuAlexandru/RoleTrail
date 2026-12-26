import pytest
from config import ROOT
from cv_engine.profile_loader import load_profile
from cv_engine.tailoring import local_selection
from cv_engine.validator import resolve


@pytest.mark.parametrize("kind", ["skill", "project", "bullet", "summary"])
def test_reject_inventions(kind):
    profile = load_profile(ROOT / "master_profile.example.yaml")
    selection = local_selection(profile, {"matched_skills": ["sql"]})
    assert next(iter(resolve(profile, selection).projects)) == "data"
    if kind == "skill":
        selection.ordered_skills.append("invented")
    elif kind == "project":
        selection.selected_projects[0].project_id = "invented"
    elif kind == "bullet":
        selection.selected_projects[0].bullet_ids.append("invented")
    else:
        selection.summary_variant_id = "invented"
    with pytest.raises(ValueError):
        resolve(profile, selection)

def test_gemini_request(monkeypatch):
    from unittest.mock import patch
    from cv_engine.tailoring import gemini_selection

    profile = load_profile(ROOT / "master_profile.example.yaml")
    gap = {"matched_skills": ["sql"]}
    expected = local_selection(profile, gap)
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    with patch("google.genai.Client") as client:
        call = client.return_value.__enter__.return_value.models.generate_content
        call.return_value.text = expected.model_dump_json()
        selection = gemini_selection({"title": "Dev", "raw_description": "SQL"}, profile, gap)
        assert selection == expected
        assert profile.contact.email not in call.call_args.kwargs["contents"]
        assert call.call_args.kwargs["config"].response_json_schema
