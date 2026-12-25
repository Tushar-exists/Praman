import re
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field

from .data import Passage
from .index import Index

HINDI = re.compile(r"[\u0900-\u097f]")
RRF_K = 60


@dataclass(frozen=True)
class Settings:
    candidates: int = 20  # passages reranked on the first try
    wide_candidates: int = 100  # passages reranked when the first try looks weak
    read: int = 5  # passages the reader sees
    weak_below: float = 0.0  # best rerank score that triggers the wider search
    answer_above: float = 0.0  # reader confidence needed to answer at all


@dataclass(frozen=True)
class Evidence:
    passage: Passage
    score: float
    position: int  # in the index
    ranks: dict[str, int] = field(default_factory=dict)  # its place in each search, from 1


@dataclass
class Result:
    answer: str | None = None
    quote: tuple[int, int] | None = None  # where the answer sits in evidence[0]
    confidence: float = 0.0
    corrected: bool = False
    evidence: list[Evidence] = field(default_factory=list)
    candidates: list[int] = field(default_factory=list)  # every passage that was reranked
    timings_ms: dict[str, float] = field(default_factory=dict)

    @contextmanager
    def timed(self, step: str) -> Iterator[None]:
        start = time.perf_counter()
        yield
        spent = (time.perf_counter() - start) * 1000
        self.timings_ms[step] = round(self.timings_ms.get(step, 0) + spent, 1)


def fuse(*rankings: list[int]) -> list[int]:
    """Reciprocal rank fusion: a passage scores 1/(60 + rank) in each list it appears in."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, passage in enumerate(ranking, 1):
            scores[passage] = scores.get(passage, 0) + 1 / (RRF_K + rank)
    return sorted(scores, key=scores.get, reverse=True)


def _sample(index: Index) -> list[str]:
    return [passage.text for passage in index.passages[:5]]


class Praman:
    def __init__(self, index: Index, embedder, reranker, reader, settings: Settings = Settings()):
        self.index, self.settings = index, settings
        self.embedder, self.reranker, self.reader = embedder, reranker, reader

    def ask(self, question: str, index: Index | None = None) -> Result:
        result, settings, index = Result(), self.settings, index or self.index
        with result.timed("search"):
            searches = self.search(question, settings.wide_candidates, index)
            ranking = fuse(*searches.values())[: settings.wide_candidates]
        with result.timed("rerank"):
            scored = self.rerank(question, ranking[: settings.candidates], index)
        if not scored or scored[0].score < settings.weak_below:
            result.corrected = True
            with result.timed("rerank"):
                scored += self.rerank(question, ranking[settings.candidates :], index)
                scored.sort(key=lambda e: -e.score)
        if not scored:
            return result
        result.candidates = [e.position for e in scored]
        best = scored[: settings.read]
        for place, evidence in enumerate(best, 1):
            evidence.ranks["rerank"] = place
            for name, found in searches.items():
                if evidence.position in found:
                    evidence.ranks[name] = found.index(evidence.position) + 1
        with result.timed("read"):
            self.read(question, best, result)
        return result

    def search(self, question: str, k: int, index: Index) -> dict[str, list[int]]:
        by_meaning = {"meaning": index.by_meaning(self.embedder.question(question), k)}
        # Passages in another script share no words with the question, only stray numbers.
        if HINDI.search(question) and not any(map(HINDI.search, _sample(index))):
            return by_meaning
        return {"words": index.by_words(question, k)} | by_meaning

    def rerank(self, question: str, candidates: list[int], index: Index) -> list[Evidence]:
        if not candidates:
            return []
        passages = [index.passages[i] for i in candidates]
        scores = self.reranker.scores(question, [p.text for p in passages])
        return sorted(map(Evidence, passages, scores, candidates), key=lambda e: -e.score)

    def read(self, question: str, evidence: list[Evidence], result: Result) -> None:
        spans = self.reader.read(question, [e.passage.text for e in evidence])
        best = max(range(len(spans)), key=lambda i: spans[i].confidence)
        span = spans[best]
        result.confidence = span.confidence
        result.evidence = [evidence[best], *evidence[:best], *evidence[best + 1 :]]
        if span.confidence >= self.settings.answer_above:
            # The tokenizer counts the space before a word as part of it.
            found = evidence[best].passage.text[span.start : span.end]
            start = span.start + len(found) - len(found.lstrip())
            result.answer, result.quote = found.strip(), (start, start + len(found.strip()))
