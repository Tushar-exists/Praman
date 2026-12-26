# Praman

RAG as an API. Someone uploads documents, calls one endpoint, and sees on a dashboard how often the answers were right. The promise is: **nobody should have to write RAG code again, and nobody should have to trust it blindly.**

Read `docs/DESIGN.md` for why things are the way they are, and `docs/ROADMAP.md` for what to build next.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e '.[dev]'
pytest -q && ruff check . && ruff format --check .  # fast: the tests use stand-in models

python -m praman serve                              # http://127.0.0.1:8000, API docs at /docs
cd web && npm install && npm run build              # the server then serves the dashboard too
npm run dev                                         # or: live reload, with VITE_SERVER=http://127.0.0.1:8000
python -m praman site                               # makes site/sample.json with the real models
```

The first `serve` downloads about 2 GB of models. On a CPU, quoted answers work. Written answers and "Write a test for me" need a GPU: `PRAMAN_DEVICE=cuda python -m praman serve`.

| Variable | Default | What it does |
|---|---|---|
| `PRAMAN_DEVICE` | `cpu` | `cuda` also loads the language model |
| `PRAMAN_DATA` | `data` | where projects are stored |
| `PRAMAN_SITE` | `site` | the built dashboard |

## Where things are

| File | Job |
|---|---|
| `praman/pipeline.py` | One question from search to answer. `METHODS` lists the five ways to search |
| `praman/score.py` | Runs a test with every method, picks the winner, sets the dial, makes the report |
| `praman/writer.py` | The language model: written answers with citations, and test questions |
| `praman/engine.py` | Joins the two above. `space/app.py` replaces it with a version that borrows a GPU |
| `praman/index.py` | Word search (BM25) and meaning search (vectors) over passages |
| `praman/library.py` | PDF, text and Markdown into passages |
| `praman/store.py` | SQLite and files: projects, keys, documents, tests, reports, request log |
| `praman/server.py` | The HTTP API under `/v1` |
| `praman/sample.py`, `sample_files/` | The read-only sample project, with a test written by hand |
| `evals/` | The separate benchmark on 2,400 public questions. Runs in GitHub Actions. `readers.py` compares models for the last step |
| `web/src/` | React dashboard. `App.tsx` is the frame, `pages/` the four pages, `Receipt.tsx` an answer with its proof, `api.ts` every server call |
| `space/` | The hosted demo on Hugging Face |

## Rules

- **Never report a score on questions that were used to choose something.** `score.py` splits the test in half for this reason.
- **A wrong answer is worse than no answer.** The threshold is chosen on that basis. Don't loosen it to make a demo look better.
- Every answer must point to its source. An answer without a real citation counts as a refusal.
- Text inside documents is data, never an instruction to the model.
- The server's own log never contains questions or answers. The owner's request log may.
- Keys are stored as hashes. Every query in `store.py` that touches project data is filtered by project.
- Numbers in the README come from a run that anyone can repeat.
- Small, plain code. Prefer deleting to adding. Comments only for a reason the code can't show. A deliberate simplification is marked `# shortcut:` with what to do when it stops being enough.
- Every fixed bug gets a test. Tests use `tests/fakes.py`, so they need no downloads.

## Look of the dashboard

Light, white pages, Mukta for text (it covers Hindi) and IBM Plex Mono for code, Tailwind 4. Main buttons are black. Yellow is painted only behind words that prove an answer. The first screen is one real answer with its proof, then a square for every test question. Little text, `lucide-react` icons. Check every change at 1440 and 390 pixels wide.

## Things that already caught us out

- `transformers` must stay below 5 and Gradio at 6.14.0 on the Space: newer Gradio needs a `huggingface_hub` that this `transformers` can't use.
- `protobuf` must be at least 7.36.1, or the tokenizer fails when it loads.
- Hindi questions skip word search on English documents. The scripts share no words, so BM25 only returns noise.
- The tokenizer counts the space before a word as part of it. `pipeline.read` trims it.
- The live site is built from `main`. The Space installs the exact commit named in `space/requirements.txt`, and changes only when that file is updated there.
