"""
FAISS Retrieval Service — persists and queries a vector index of prompt embeddings.
"""
import os
import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional

from backend.config import settings
from backend.services.embedding_service import embedding_service


class RetrievalService:
    """Manages a FAISS flat-L2 index for semantic prompt retrieval."""

    def __init__(self):
        self._index = None
        self._metadata: List[Dict[str, Any]] = []  # parallel list to index vectors
        self._index_path = Path(settings.faiss_index_path)
        self._index_path.mkdir(parents=True, exist_ok=True)
        self._index_file = self._index_path / "prompts.index"
        self._meta_file = self._index_path / "prompts_meta.json"
        self._load()

    def _load(self):
        """Load index and metadata from disk if they exist."""
        try:
            import faiss
            if self._index_file.exists() and self._meta_file.exists():
                self._index = faiss.read_index(str(self._index_file))
                with open(self._meta_file, "r", encoding="utf-8") as f:
                    self._metadata = json.load(f)
        except Exception:
            self._index = None
            self._metadata = []

    def _save(self):
        """Persist index and metadata to disk."""
        try:
            import faiss
            if self._index is not None:
                faiss.write_index(self._index, str(self._index_file))
            with open(self._meta_file, "w", encoding="utf-8") as f:
                json.dump(self._metadata, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[RetrievalService] Warning: could not save index: {e}")

    def _ensure_index(self, dim: int):
        """Create a new flat L2 index if none exists."""
        import faiss
        if self._index is None:
            self._index = faiss.IndexFlatL2(dim)

    def add_prompt(self, prompt_id: int, text: str, metadata: Dict[str, Any] = None):
        """Embed and add a prompt to the FAISS index."""
        vec = embedding_service.embed_numpy(text).reshape(1, -1)
        dim = vec.shape[1]
        self._ensure_index(dim)
        self._index.add(vec)
        entry = {"prompt_id": prompt_id, "text": text, **(metadata or {})}
        self._metadata.append(entry)
        self._save()

    def search(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Return the top-k most similar prompts to the query."""
        if self._index is None or self._index.ntotal == 0:
            return []
        vec = embedding_service.embed_numpy(query).reshape(1, -1)
        k = min(k, self._index.ntotal)
        distances, indices = self._index.search(vec, k)
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx == -1:
                continue
            entry = self._metadata[idx].copy()
            entry["similarity_score"] = round(float(1 / (1 + dist)), 4)
            results.append(entry)
        return results

    @property
    def total_indexed(self) -> int:
        return self._index.ntotal if self._index else 0


retrieval_service = RetrievalService()
