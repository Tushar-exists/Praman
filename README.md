# Praman

**Praman** (प्रमाण, "proof") is RAG as an API. Upload your documents, call one endpoint, and see on a dashboard how often it is right.

```python
import requests

API, KEY = "http://127.0.0.1:8000/v1", {"Authorization": "Bearer pk_..."}

requests.post(f"{API}/documents?name=policy.pdf", headers=KEY, data=open("policy.pdf", "rb"))
reply = requests.post(
    f"{API}/ask", headers=KEY, json={"question": "How much leave do we get?"}
).json()

reply["answer"]  # the exact words from your document, or None
reply["sources"]  # the passages behind it
```

## What it does for you

| | |
|---|---|
| **Search** | By words, by meaning, or both, with reranking and a second, wider look |
| **Choose** | Tries five methods on your documents and keeps the one that works best |
| **Prove** | Every answer points to its source. If there is no proof, it says so |
| **Measure** | Writes a test from your documents and reports right, wrong and not answered |

The score comes from questions that were not used to choose anything.

## Run it

```bash
pip install -e .
(cd web && npm install && npm run build)
python -m praman serve      # http://127.0.0.1:8000
```

Quoted answers run on a CPU. Written answers and automatic tests need a GPU: `PRAMAN_DEVICE=cuda python -m praman serve`.

## Status

This is a working base. It has no accounts yet, runs on one server, and takes PDF, text and Markdown up to 5 MB. What comes next is in the [roadmap](docs/ROADMAP.md), and the decisions and mistakes are in the [design notes](docs/DESIGN.md).

---

<p align="center"><sub>Built by <a href="https://github.com/Tushar-exists">Tushar Kumar Bhushan</a> · MIT licence</sub></p>
