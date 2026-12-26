import json
import logging
import urllib.request
from pathlib import Path

import spaces  # must come before anything that loads torch
from fastapi import HTTPException
from gradio import Server

from praman.engine import Engine
from praman.models import Embedder, Reader, Reranker
from praman.pipeline import Praman
from praman.sample import add_sample
from praman.server import add_routes
from praman.store import Store
from praman.writer import Writer

SAMPLE = "https://tushar-exists.github.io/Praman/sample.json"
BUSY = "No free GPU right now, or today's free share is used up. Quoted answers still work."

logging.basicConfig(level=logging.INFO)
fast, steady = (
    Praman(None, Embedder(device=d), Reranker(device=d), Reader(device=d)) for d in ("cuda", "cpu")
)
on_gpu, on_cpu = Engine(fast, Writer()), Engine(steady)


@spaces.GPU(duration=20)
def gpu_ask(*args):
    return on_gpu.ask(*args)


@spaces.GPU(duration=60)
def gpu_questions(index):
    return on_gpu.questions(index)


@spaces.GPU(duration=60)
def gpu_score(index, tests):
    return on_gpu.score(index, tests)


class Borrowed(Engine):
    """Uses the shared GPU when there is one, and the CPU for whatever a CPU can do in time."""

    def ask(self, question, index, settings, written):
        if not written:  # small enough that waiting for a GPU would take longer
            return on_cpu.ask(question, index, settings, written)
        return self._need(gpu_ask, question, index, settings, written)

    def questions(self, index):
        return self._need(gpu_questions, index)

    def score(self, index, tests):
        try:
            return gpu_score(index, tests)
        except Exception as error:
            logging.warning("scoring on the CPU: %s", error)
            return on_cpu.score(index, tests)

    @staticmethod
    def _need(work, *args):
        try:
            return work(*args)
        except Exception as error:
            logging.warning("no GPU: %s", error)
            raise HTTPException(503, BUSY) from error


def ready_report():
    """The website's build has already scored the sample. Doing it again would slow the start."""
    try:
        with urllib.request.urlopen(SAMPLE, timeout=20) as response:
            return json.load(response)["project"]["report"]
    except Exception as error:
        logging.warning("scoring the sample here: %s", error)
        return None


store = Store(Path("data/projects"))
add_sample(store, steady, ready_report())
app = add_routes(Server(), Borrowed(steady, on_gpu.writer), store)
app.launch(server_name="0.0.0.0", server_port=7860)
