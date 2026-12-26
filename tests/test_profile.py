from config import ROOT
from cv_engine.profile_loader import load_profile


def test_example():
    assert len(load_profile(ROOT / "master_profile.example.yaml").projects) == 3
