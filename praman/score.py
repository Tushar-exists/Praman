"""Finds out how often Praman is right on someone's own documents, and which method suits them."""

import random
import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass, replace

import numpy as np

from .index import Index
from .pipeline import METHODS, Praman, Settings
from .writer import TestQuestion

# Nothing in a company's documents should answer these. A good system refuses them.
OUTSIDE = [
    "Who painted the ceiling of the Sistine Chapel?",
    "What is the boiling point of nitrogen?",
    "Which river flows through Baghdad?",
    "Who won the 1983 cricket World Cup?",
    "How many bones does an adult human have?",
    "What is the capital of Mongolia?",
    "Who wrote the novel Godaan?",
    "What year did the Berlin Wall fall?",
]
ALWAYS = -1e9


@dataclass
class Item:
    question: str
    expected: str | None
    answer: str | None
    confidence: float
    source: str | None
    held_out: bool  # True when nothing was chosen or tuned using this question
    outcome: str = ""


class Remembered:
    """The methods share most of their work, so each pair is compared and read only once."""

    def __init__(self, reranker, reader):
        self.reranker, self.reader = reranker, reader
        self.known_scores, self.known_spans = {}, {}

    def scores(self, question: str, texts: list[str]) -> list[float]:
        return self._ask(self.known_scores, self.reranker.scores, question, texts)

    def read(self, question: str, texts: list[str]) -> list:
        return self._ask(self.known_spans, self.reader.read, question, texts)

    @staticmethod
    def _ask(known: dict, model, question: str, texts: list[str]) -> list:
        new = [t for t in dict.fromkeys(texts) if (question, t) not in known]
        if new:
            known.update(zip(((question, t) for t in new), model(question, new), strict=True))
        return [known[question, t] for t in texts]


def words_of(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def same(answer: str, expected: str) -> bool:
    """Right when the expected words are all there without much else around them."""
    ours, theirs = words_of(answer), words_of(expected)
    shared = sum(min(ours.count(w), theirs.count(w)) for w in set(theirs))
    return bool(theirs) and shared == len(theirs) and len(ours) <= len(theirs) + 6


def outcome(item: Item, answer_above: float) -> str:
    answered = item.answer is not None and item.confidence >= answer_above
    if item.expected is None:
        return "wrong" if answered else "right"
    if not answered:
        return "missed"
    return "right" if same(item.answer, item.expected) else "wrong"


def points(items: Iterable[Item], answer_above: float) -> float:
    """A wrong answer costs a point, a missed one costs nothing. Silence beats a false answer."""
    value = {"right": 1, "missed": 0, "wrong": -1}
    return float(np.mean([value[outcome(item, answer_above)] for item in items]))


def best_threshold(items: list[Item]) -> float:
    options = np.arange(-6, 14, 0.5)
    values = [points(items, t) for t in options]
    # Several settings often tie on a small test. The middle one is the least fragile.
    best = [t for t, v in zip(options, values, strict=True) if v == max(values)]
    return float(best[len(best) // 2])


def run(praman: Praman, index: Index, tests: list[TestQuestion], seed: int = 7) -> dict:
    """One half of the questions chooses the method and threshold. The other half is the score."""
    tests = tests + [TestQuestion(q, None) for q in OUTSIDE]
    random.Random(seed).shuffle(tests)
    tests.sort(key=lambda t: t.answer is None)  # so that both halves get both kinds
    shared = Remembered(praman.reranker, praman.reader)
    tester = Praman(index, praman.embedder, shared, shared)
    results = {}
    for method in METHODS:
        settings = Settings(method=method, answer_above=ALWAYS)
        results[method] = [
            examine(tester, test, settings, held_out=bool(n % 2)) for n, test in enumerate(tests)
        ]

    chosen, table = {}, []
    for method, rows in results.items():
        tune = [item for item, _ in rows if not item.held_out]
        held = [(item, place) for item, place in rows if item.held_out]
        threshold = best_threshold(tune)
        chosen[method] = (points(tune, threshold), threshold)
        places = [place for item, place in held if item.expected is not None]
        table.append(
            {
                "method": method,
                "label": METHODS[method],
                "first": share(p == 1 for p in places),
                "top5": share(p is not None and p <= 5 for p in places),
                "right": share(outcome(i, threshold) == "right" for i, _ in held),
            }
        )
    # The first of the best wins a tie, because it is the simpler and faster one.
    method = max(chosen, key=lambda m: chosen[m][0])
    threshold = chosen[method][1]
    items = [item for item, _ in results[method]]
    for item in items:
        item.outcome = outcome(item, threshold)
        if item.confidence < threshold:
            item.answer = None
    counted = [item.outcome for item in items if item.held_out]
    return {
        "method": method,
        "answer_above": threshold,
        "questions": len(items),
        "score": {k: counted.count(k) for k in ("right", "missed", "wrong")},
        "methods": table,
        "items": [asdict(item) for item in items],
    }


def examine(praman: Praman, test: TestQuestion, settings: Settings, held_out: bool):
    result = praman.ask(test.question, settings=settings)
    place = None
    if test.answer is not None:
        for number, evidence in enumerate(result.evidence_in_order(), 1):
            known = test.passage is not None
            if evidence.passage.id == test.passage if known else holds(evidence, test.answer):
                place = number
                break
    source = result.evidence[0].passage.title if result.evidence else None
    item = Item(
        test.question, test.answer, result.answer, round(result.confidence, 2), source, held_out
    )
    return item, place


def holds(evidence, answer: str) -> bool:
    return f" {' '.join(words_of(answer))} " in f" {' '.join(words_of(evidence.passage.text))} "


def share(values: Iterable[bool]) -> float:
    values = list(values)
    return round(sum(values) / len(values), 3) if values else 0.0


def settings_from(report: dict | None) -> Settings:
    if not report:
        return Settings()
    return replace(Settings(), method=report["method"], answer_above=report["answer_above"])
