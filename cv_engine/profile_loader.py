import os
from pathlib import Path
import yaml
from config import ROOT
from cv_engine.models import Profile


def load_profile(path: Path | None = None) -> Profile:
    path = path or ROOT / os.getenv("MASTER_PROFILE_PATH", "master_profile.yaml")
    return Profile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8-sig")))
