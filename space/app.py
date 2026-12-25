import io
import logging
import tarfile
import urllib.request
from pathlib import Path

import spaces  # must come before anything that loads torch
from gradio import Server

from praman.index import Index
from praman.library import Library
from praman.models import Embedder, Reader, Reranker
from praman.pipeline import Praman
from praman.server import add_routes

INDEX = "https://tushar-exists.github.io/Praman/index.tar.gz"

logging.basicConfig(level=logging.INFO)
with urllib.request.urlopen(INDEX) as response:
    packed = io.BytesIO(response.read())
with tarfile.open(fileobj=packed) as archive:
    archive.extractall("data", filter="data")
index = Index.load(Path("data/index"))
fast, steady = (
    Praman(index, Embedder(device=d), Reranker(device=d), Reader(device=d)) for d in ("cuda", "cpu")
)


@spaces.GPU(duration=10)
def ask_on_gpu(question):
    return fast.ask(question)


def ask(question, document=None):
    if document:  # small, and sending it to the GPU would take longer than answering
        return steady.ask(question, document)
    try:
        return ask_on_gpu(question)
    except Exception as error:  # no free GPU, or this visitor's quota is used up
        logging.warning("answering on the CPU: %s", error)
        return steady.ask(question)


app = add_routes(Server(), ask, index, Library(steady.embedder))
app.launch(server_name="0.0.0.0", server_port=7860)
