import re
import numpy as np
from embeddings import encode
from cv_engine.models import Profile
from cv_engine.skill_catalog import normalize, extract


def analyze(job: dict, profile: Profile) -> dict:
    known = {normalize(s) for group in profile.skills.values() for s in group}
    known.update(normalize(t) for p in profile.projects.values() for t in p.tags)
    jd = job["title"] + "\n" + job["raw_description"]
    wanted = extract(jd, known)
    preferred = set()
    for line in jd.splitlines():
        if re.search(r"preferred|nice to have|bonus|a plus", line, re.I):
            preferred.update(extract(line, known))
    vec = job.get("embedding")
    if vec is None:
        vec = encode(jd)
    if hasattr(vec, 'to_numpy'):
        vec = vec.to_numpy()
    candidate = encode(", ".join(sorted(known)) + ". " + " ".join(profile.summaries.values()))
    norm = np.linalg.norm(vec) * np.linalg.norm(candidate)
    return {"semantic_score": float(np.dot(vec, candidate) / norm) if norm else 0.0,
            "existing_compatibility_score": job.get("similarity_score"),
            "matched_skills": sorted(wanted & known),
            "missing_keywords": sorted(wanted - known),
            "missing_preferred_skills": sorted(preferred - known),
            "missing_required_skills": sorted(wanted - preferred - known)}
