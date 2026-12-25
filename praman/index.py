import hashlib
import json
from dataclasses import asdict
from pathlib import Path

import bm25s
import numpy as np

from .data import Passage


class Index:
    def __init__(self, passages: list[Passage], vectors: np.ndarray, words: bm25s.BM25):
        self.passages = passages
        self.vectors = vectors
        self.words = words
        ids = "".join(p.id for p in passages)
        self.version = hashlib.sha256(ids.encode() + vectors.tobytes()).hexdigest()[:12]

    @classmethod
    def build(cls, passages: list[Passage], embedder) -> "Index":
        texts = [f"{p.title}. {p.text}" for p in passages]
        words = bm25s.BM25()
        words.index(_tokens(texts), show_progress=False)
        return cls(passages, embedder.passages(texts), words)

    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        lines = (json.dumps(asdict(p), ensure_ascii=False) for p in self.passages)
        (folder / "passages.jsonl").write_text("\n".join(lines), encoding="utf-8")
        np.save(folder / "vectors.npy", self.vectors)
        self.words.save(folder / "bm25")

    @classmethod
    def load(cls, folder: Path) -> "Index":
        lines = (folder / "passages.jsonl").read_text(encoding="utf-8").split("\n")
        passages = [Passage(**json.loads(line)) for line in lines]
        return cls(passages, np.load(folder / "vectors.npy"), bm25s.BM25.load(folder / "bm25"))

    def by_words(self, question: str, k: int) -> list[int]:
        tokens = _tokens([question])
        if not tokens[0]:
            return []
        found, scores = self.words.retrieve(
            tokens, k=min(k, len(self.passages)), show_progress=False
        )
        return [int(i) for i, s in zip(found[0], scores[0], strict=True) if s > 0]

    def by_meaning(self, vector: np.ndarray, k: int) -> list[int]:
        # shortcut: exact search over all vectors, about 1 ms per 20k passages.
        # Move to an approximate index such as pgvector's HNSW past a few million.
        scores = self.vectors @ vector
        k = min(k, len(scores))
        best = np.argpartition(-scores, k - 1)[:k]
        return [int(i) for i in best[np.argsort(-scores[best])]]


def _tokens(texts: list[str]) -> list[list[str]]:
    return bm25s.tokenize(texts, stopwords="en", return_ids=False, show_progress=False)
