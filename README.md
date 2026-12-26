# Praman

**Praman** (प्रमाण, "proof") is RAG as an API. Upload your documents, call one endpoint, and see on a dashboard how often it is right.

**[Open the live dashboard](https://tushar-exists.github.io/Praman/)**. It opens with a tested example.

<p align="center"><a href="https://tushar-exists.github.io/Praman/"><img src="assets/dashboard.png" alt="The Praman dashboard: one answer, the words in the document that prove it, and a square for every test question" width="100%"></a></p>

```python
import requests

API, KEY = "https://xzist09-praman.hf.space/v1", {"Authorization": "Bearer YOUR_KEY"}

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
| **Measure** | Writes a test from your documents and shows what happened to every question |
| **Limit** | You say how many wrong answers you'll accept. It answers less, and tells you if the test is too small to be sure |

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
