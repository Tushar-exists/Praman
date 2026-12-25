"""Documents that visitors upload. Each becomes a small index that lives in memory for a while."""

import io
import re
import threading
from collections import OrderedDict
from uuid import uuid4

from .data import Passage, passage_id
from .index import Index

WORDS = 110  # close to the length of the passages the thresholds were tuned on
MAX_PASSAGES = 400
MAX_DOCUMENTS = 30
_SENTENCE = re.compile(r"(?<=[.!?।])\s+")


class Unreadable(ValueError):
    """The message is shown to the visitor."""


def read_document(raw: bytes) -> str:
    if raw.startswith(b"%PDF"):
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError

        try:
            text = "\n\n".join(page.extract_text() for page in PdfReader(io.BytesIO(raw)).pages)
        except PyPdfError as error:
            raise Unreadable("This PDF is damaged or locked.") from error
        if not text.strip():
            raise Unreadable("This PDF holds only pictures of text. Try one with real text.")
        return text
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise Unreadable("Use a PDF, or a plain text or Markdown file.") from error


def split(text: str, title: str) -> list[Passage]:
    """Passages of whole sentences. A sentence that is longer than a passage stays in one piece."""
    passages, current, length = [], [], 0
    for paragraph in re.split(r"\n\s*\n", text):
        for sentence in _SENTENCE.split(" ".join(paragraph.split())):
            words = len(sentence.split())
            if current and length + words > WORDS:
                passages.append(" ".join(current))
                current, length = [], 0
            if words:
                current.append(sentence)
                length += words
    if current:
        passages.append(" ".join(current))
    return [Passage(passage_id(text), title, text) for text in dict.fromkeys(passages)]


class Library:
    # shortcut: one process, and a restart empties it. Keep the indexes in a database to scale out.
    def __init__(self, embedder):
        self.embedder = embedder
        self._indexes: OrderedDict[str, Index] = OrderedDict()
        self._lock = threading.Lock()

    def add(self, name: str, raw: bytes) -> tuple[str, Index]:
        passages = split(read_document(raw), name)
        if not passages:
            raise Unreadable("There is no text in this file.")
        if len(passages) > MAX_PASSAGES:
            pages = MAX_PASSAGES * WORDS // 400
            raise Unreadable(f"This document is too long. The limit is about {pages} pages.")
        key, index = uuid4().hex, Index.build(passages, self.embedder)
        with self._lock:
            self._indexes[key] = index
            while len(self._indexes) > MAX_DOCUMENTS:
                self._indexes.popitem(last=False)
        return key, index

    def get(self, key: str) -> Index | None:
        with self._lock:
            if key in self._indexes:
                self._indexes.move_to_end(key)
            return self._indexes.get(key)
