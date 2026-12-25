import logging
import os
import time
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .pipeline import Praman, Result

log = logging.getLogger("praman")
PAGE = Path(__file__).with_name("index.html")


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=500)


def describe(result: Result) -> dict:
    return {
        "status": "answered" if result.answer else "refused",
        "answer": result.answer,
        "quote": result.quote,
        "confidence": round(result.confidence, 2),
        "searched_wider": result.corrected,
        "evidence": [
            {"id": e.passage.id, "title": e.passage.title, "text": e.passage.text}
            for e in result.evidence
        ],
        "timings_ms": result.timings_ms,
    }


def create_app(praman: Praman) -> FastAPI:
    app = FastAPI(title="Praman")

    @app.get("/", response_class=HTMLResponse)
    def page():
        return PAGE.read_text(encoding="utf-8")

    @app.get("/health")
    def health():
        index = praman.index
        return {"status": "ok", "index": index.version, "passages": len(index.passages)}

    # A plain function, so FastAPI runs the models in a worker thread and /health stays quick.
    @app.post("/ask")
    def ask(request: Ask):
        started = time.perf_counter()
        reply = describe(praman.ask(request.question))
        request_id = uuid4().hex
        # The question itself is not logged: people type private things into search boxes.
        log.info(
            "id=%s index=%s status=%s wider=%s ms=%.0f",
            request_id,
            praman.index.version,
            reply["status"],
            reply["searched_wider"],
            (time.perf_counter() - started) * 1000,
        )
        return {"request_id": request_id, "index": praman.index.version, **reply}

    return app


def app_from_env() -> FastAPI:
    from .index import Index
    from .models import Embedder, Reader, Reranker

    logging.basicConfig(level=logging.INFO)
    index = Index.load(Path(os.environ.get("PRAMAN_INDEX", "data/index")))
    praman = Praman(index, Embedder(), Reranker(), Reader())
    praman.ask("warm up")
    return create_app(praman)
