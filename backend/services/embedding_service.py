"""
Embedding Service — generates vector embeddings using SentenceTransformers.
"""
from functools import lru_cache
from typing import List
import numpy as np


MODEL_NAME = "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def _load_model():
    """Load the SentenceTransformer model once and cache it."""
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL_NAME)


class EmbeddingService:

    def embed(self, text: str) -> List[float]:
        """Embed a single text string. Returns a flat float list."""
        model = _load_model()
        embedding = model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Embed a batch of texts. Returns list of float lists."""
        model = _load_model()
        embeddings = model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()

    def embed_numpy(self, text: str) -> np.ndarray:
        """Embed a single text and return as float32 numpy array."""
        model = _load_model()
        return model.encode(text, convert_to_numpy=True).astype("float32")


embedding_service = EmbeddingService()
