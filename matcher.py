from pathlib import Path
import numpy as np
from embeddings import MODEL_NAME, model as embedding_model
from ranking import compatibility, skills
from db import get_jobs_to_rank, update_job_embeddings


PROFILE_PATH = Path(__file__).resolve().parent / "profile.md"


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    if hasattr(vec_b, 'to_numpy'):
        vec_b = vec_b.to_numpy()
    norm_a = np.linalg.norm(vec_a)
    norm_b = np.linalg.norm(vec_b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / (norm_a * norm_b))


def run_semantic_matching(stats=None) -> int:
    """Computes vector embeddings for new jobs and scores them against profile.md."""
    if not PROFILE_PATH.exists():
        raise FileNotFoundError(f"Candidate profile not found at {PROFILE_PATH}")

    pending = get_jobs_to_rank()
    if stats is not None:
        stats["newly_scored"] = sum(job["embedding"] is None for job in pending)
    if not pending:
        print("      No pending jobs.")
        return 0

    print(f"      Loading embedding model ({MODEL_NAME})...")
    model = embedding_model()

    profile_text = PROFILE_PATH.read_text(encoding="utf-8")
    profile_vec = model.encode(profile_text, normalize_embeddings=True)

    job_texts = [
        f"Job Title: {job['title']}. Company: {job['company']}. Location: {job['location']}. Details: {job['raw_description']}"
        for job in pending if job["embedding"] is None
    ]

    print(f"      Encoding {len(job_texts)} job descriptions...")
    vectors = iter(model.encode(job_texts, normalize_embeddings=True) if job_texts else [])
    profile_skills = skills(profile_text)
    updates = []
    for job in pending:
        vector = job["embedding"]
        new_embedding = None
        if vector is None:
            vector = next(vectors)
            new_embedding = vector.tolist()
        score = compatibility(job, profile_skills, cosine_similarity(profile_vec, vector))
        updates.append((new_embedding, score, job["id"]))

    update_job_embeddings(updates)
    return len(updates)
