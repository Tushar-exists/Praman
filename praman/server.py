import logging
import os
import time
from collections.abc import Callable
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .index import Index
from .library import Library, Unreadable
from .pipeline import Praman, Result

log = logging.getLogger("praman")
SITES = ["https://tushar-exists.github.io", "http://localhost:5173"]
MAX_BYTES = 5_000_000

Answer = Callable[[str, Index | None], Result]


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    document: str | None = None


def describe(result: Result) -> dict:
    return {
        "status": "answered" if result.answer else "refused",
        "answer": result.answer,
        "quote": result.quote,
        "confidence": round(result.confidence, 2),
        "searched_wider": result.corrected,
        "evidence": [
            {
                "id": e.passage.id,
                "title": e.passage.title,
                "text": e.passage.text,
                "position": e.position,
                "ranks": e.ranks,
            }
            for e in result.evidence
        ],
        "candidates": result.candidates,
        "timings_ms": result.timings_ms,
    }


def add_routes(app: FastAPI, answer: Answer, index: Index, library: Library) -> FastAPI:
    app.add_middleware(
        CORSMiddleware, allow_origins=SITES, allow_methods=["*"], allow_headers=["*"]
    )

    @app.get("/health")
    def health():
        return {"status": "ok", "index": index.version, "passages": len(index.passages)}

    # Plain functions, so FastAPI runs the models in a worker thread and /health stays quick.
    @app.post("/ask")
    def ask(request: Ask):
        started = time.perf_counter()
        chosen = library.get(request.document) if request.document else None
        if request.document and not chosen:
            raise HTTPException(404, "That document has expired. Upload it again.")
        reply = describe(answer(request.question, chosen))
        request_id = uuid4().hex
        # The question itself is not logged: people type private things into search boxes.
        log.info(
            "id=%s index=%s status=%s wider=%s ms=%.0f",
            request_id,
            (chosen or index).version,
            reply["status"],
            reply["searched_wider"],
            (time.perf_counter() - started) * 1000,
        )
        return {"request_id": request_id, "index": (chosen or index).version, **reply}

    @app.post("/documents")
    async def upload(request: Request, name: str = "Your document"):
        raw = b""
        async for part in request.stream():
            raw += part
            if len(raw) > MAX_BYTES:
                raise HTTPException(413, "Files can be up to 5 MB.")
        try:
            key, added = await run_in_threadpool(library.add, name[:120], raw)
        except Unreadable as problem:
            raise HTTPException(422, str(problem)) from problem
        return {"document": key, "name": name[:120], "passages": len(added.passages)}

    return app


def app_from_env() -> FastAPI:
    from .models import Embedder, Reader, Reranker

    logging.basicConfig(level=logging.INFO)
    index = Index.load(Path(os.environ.get("PRAMAN_INDEX", "data/index")))
    praman = Praman(index, Embedder(), Reranker(), Reader())
    praman.ask("warm up")
    app = add_routes(FastAPI(title="Praman"), praman.ask, index, Library(praman.embedder))
    site = Path(os.environ.get("PRAMAN_SITE", "site"))
    if site.exists():
        app.mount("/", StaticFiles(directory=site, html=True))
    return app
