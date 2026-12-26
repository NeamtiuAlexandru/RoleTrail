from functools import lru_cache
from typing import Any

MODEL_NAME = "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def model() -> Any:
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL_NAME)


def encode(text: str) -> list[float]:
    return model().encode(text, normalize_embeddings=True).tolist()
