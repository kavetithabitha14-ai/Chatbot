from __future__ import annotations

from typing import List, Dict, Tuple
import json
import os
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer
import faiss


class QuestionStore:
    """
    Loads a JSON knowledge base of questions.
    Builds/loads a FAISS cosine-similarity index over question texts.
    """

    def __init__(
        self,
        json_path: str,
        embedding_model_name: str = "all-mpnet-base-v2",
        index_path: str | None = None,
    ):
        self.json_path = str(json_path)
        self.embedding_model_name = embedding_model_name
        self.index_path = index_path or str(Path(json_path).with_suffix(".faiss"))
        self.meta_path = str(Path(self.index_path).with_suffix(".meta.json"))

        with open(self.json_path, "r", encoding="utf-8") as f:
            self.questions: List[Dict] = json.load(f)

        self.texts: List[str] = [q["question"] for q in self.questions]
        self.embedding_model = SentenceTransformer(self.embedding_model_name)

        if self._can_load_index():
            self._load_index()
        else:
            self._build_index()
            self._save_index()

    def _can_load_index(self) -> bool:
        return os.path.exists(self.index_path) and os.path.exists(self.meta_path)

    def _build_index(self):
        self.embeddings: np.ndarray = self.embedding_model.encode(
            self.texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=True,
        )
        emb_dim = self.embeddings.shape[1]

        self.index = faiss.IndexFlatIP(emb_dim)
        self.index.add(self.embeddings)

    def _save_index(self):
        faiss.write_index(self.index, self.index_path)
        meta = {
            "embedding_model_name": self.embedding_model_name,
            "num_questions": len(self.questions),
            "dim": int(self.embeddings.shape[1]),
        }
        with open(self.meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f)

    def _load_index(self):
        self.index = faiss.read_index(self.index_path)

    def find_similar(self, query: str, top_k: int = 5) -> List[Tuple[Dict, float]]:
        q_emb = self.embedding_model.encode(
            [query], convert_to_numpy=True, normalize_embeddings=True
        )[0]

        distances, indices = self.index.search(np.array([q_emb]), top_k)

        results: List[Tuple[Dict, float]] = []
        for score, idx in zip(distances[0], indices[0]):
            if idx < 0 or idx >= len(self.questions):
                continue
            results.append((self.questions[idx], float(score)))

        results.sort(key=lambda x: x[1], reverse=True)
        return results
