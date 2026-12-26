<p align="center">
  <a href="https://tushar-exists.github.io/Praman/"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/story-dark.svg">
    <img src="assets/story-light.svg" alt="Praman: a question, the words in the document that prove the answer, and a 19-question test. 14 handled correctly, 5 not answered, none wrong." width="86%">
  </picture></a>
</p>

<p align="center">
  <a href="https://github.com/Tushar-exists/Praman/actions/workflows/ci.yml"><img src="https://github.com/Tushar-exists/Praman/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Python-16181d?style=flat-square" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-16181d?style=flat-square" alt="FastAPI">
  <img src="https://img.shields.io/badge/PyTorch-16181d?style=flat-square" alt="PyTorch">
  <img src="https://img.shields.io/badge/React-16181d?style=flat-square" alt="React">
</p>

<p align="center">
  <b>Praman</b> (प्रमाण, "proof") is RAG as an API.<br>
  Upload your documents, call one endpoint, and see how often it is right.
</p>

<p align="center">
  <a href="https://tushar-exists.github.io/Praman/"><b>Live dashboard</b></a> &nbsp;·&nbsp;
  <a href="docs/DESIGN.md"><b>Design notes</b></a> &nbsp;·&nbsp;
  <a href="docs/ROADMAP.md"><b>Roadmap</b></a>
</p>

## Three calls instead of a pipeline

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

## How right is it?

<p align="center"><a href="https://tushar-exists.github.io/Praman/"><img src="assets/dashboard.png" alt="The Praman dashboard: one answer, the words in the document that prove it, and a square for every test question" width="100%"></a></p>

On 1,200 public questions that were never used for tuning. A third are English, a third Hindi, and a third have no answer in the documents.

| | Basic RAG | Praman |
|---|---|---|
| English questions right | 77% | 72% |
| Hindi questions right | 46% | 46% |
| Refuses when there is no answer | 0% | **81%** |
| **Right when it does answer** | **41%** | **68%** (65–72%) |

Basic RAG here means the same reading model with meaning search only, and it always answers. Praman gives up a few right answers to avoid most of the wrong ones. All the tables, with ranges, are in the `Report` workflow.

**The limit on wrong answers is not a guarantee yet.** Set to 10% on this benchmark, 14% of its answers were wrong (23 of 170). The dashboard shows the upper bound for your own test, and says when there are too few questions to be sure.

<details>
<summary><b>Run it</b></summary>

<br>

```bash
pip install -e .
(cd web && npm install && npm run build)
python -m praman serve      # http://127.0.0.1:8000
```

Quoted answers run on a CPU. Written answers and automatic tests need a GPU: `PRAMAN_DEVICE=cuda python -m praman serve`.

</details>

<details>
<summary><b>Status</b></summary>

<br>

This is a working base. It has no accounts yet, runs on one server, and takes PDF, text and Markdown up to 5 MB. What comes next is in the [roadmap](docs/ROADMAP.md), and the decisions and mistakes are in the [design notes](docs/DESIGN.md).

</details>

---

<p align="center"><sub>Built by <a href="https://github.com/Tushar-exists">Tushar Kumar Bhushan</a> · MIT licence</sub></p>
