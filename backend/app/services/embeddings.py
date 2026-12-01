from functools import lru_cache

from sentence_transformers import SentenceTransformer

from ..config import EMBEDDING_DIM, settings


@lru_cache(maxsize=1)
def _model() -> SentenceTransformer:
    return SentenceTransformer(settings.hf_embedding_model, token=settings.hf_token or None)


def embed(texts: list[str]) -> list[list[float]]:
    """Embeddings from an open-source model run locally."""
    vectors = _model().encode(texts, normalize_embeddings=True).tolist()
    if vectors and len(vectors[0]) != EMBEDDING_DIM:
        raise ValueError(f"Expected {EMBEDDING_DIM} dims, got {len(vectors[0])}")
    return vectors
