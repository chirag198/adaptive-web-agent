"""Local inference: zero-token semantic operations via sentence-transformers."""
from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from src.config import settings
from src.utils.logging import get_logger

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

logger = get_logger(__name__)

_model: "SentenceTransformer | None" = None


def get_model() -> "SentenceTransformer":
    """Lazily load the sentence-transformers model (small, ~80MB)."""
    global _model
    if _model is None:
        # Local import so test environments without the model installed still import this module.
        from sentence_transformers import SentenceTransformer

        logger.info("loading_embedding_model", model=settings.embedding_model)
        _model = SentenceTransformer(settings.embedding_model)
    return _model


def embed_text(text: str) -> list[float]:
    """Return embedding vector for a single string."""
    if not text:
        return [0.0] * settings.embedding_dimension
    model = get_model()
    vec = model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
    return vec.astype(float).tolist()


def embed_batch(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    model = get_model()
    vecs = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
    return [v.astype(float).tolist() for v in vecs]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    av, bv = np.asarray(a), np.asarray(b)
    denom = (np.linalg.norm(av) * np.linalg.norm(bv)) or 1.0
    return float(np.dot(av, bv) / denom)
