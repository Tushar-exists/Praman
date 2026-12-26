# Design

## The idea
Most RAG code is the same everywhere: split, embed, search, rerank, prompt. The part that differs is whether it works on *your* documents, and that is the part people skip. Praman does the common part for you and measures the rest.

## Path of a question
1. **Search** by words (BM25) and by meaning (multilingual vectors). Reciprocal rank fusion joins the two lists.
2. **Rerank** the top 20 with a model that reads the question and passage together.
3. **Second look.** If even the best passage scores badly, 100 are compared instead of 20.
4. **Read.** A reading model marks the exact words that answer the question. Its confidence is how much likelier those words are than "no answer here".
5. **Answer or refuse,** depending on the threshold for that project.
6. **Write,** if asked to: a language model answers from the same passages. If it cites nothing, or cites a passage it wasn't given, the reply becomes a refusal.

## How a project is scored
- Test questions come from a language model that sees one passage at a time, or from you. A question is kept only if its answer is in the passage word for word and isn't given away by the question.
- Eight questions that no company document answers are added. The right reply to them is a refusal.
- Every method answers every question. One half of the questions picks the method and threshold. The score is measured on the other half.
- Right is +1, a refusal is 0, wrong is −1. So the threshold settles where silence beats guessing.
- If two methods tie, the simpler and faster one wins.

## Trade-offs

| Choice | What it gives | What it costs |
|---|---|---|
| **Quotes by default, written answers on request** | An exact quote can't be invented, and needs no GPU | It reads less naturally, and can't join facts from two places |
| **Questions written from single passages** | A test in a minute, for any document | They are easier than real questions, because they borrow the passage's words. Real use will score lower |
| **SQLite and files** | One process, nothing to set up | One server. Postgres and object storage come later |
| **An index is replaced whole** | A crash never leaves half an index | Each upload rewrites the project's index. Fine at 600 passages, not at 600,000 |
| **Exact vector search** | Always finds the nearest passage, about 1 ms for 20,000 | Needs an approximate index beyond a few million |
| **Keys in the browser** | No accounts to build yet | Anyone with the key has the project |

## What broke
**It answered with confidence and was wrong.** "When was the first iPhone released?" returned the date of an iPod. The passages held no answer, and the threshold was a guess. That is why every project now gets its own threshold from its own test, and why the test includes questions with no answer.

**The benchmark needed ten hours.** It ran one question every 15 seconds and hit the time limit a quarter of the way through. It is now split between 16 machines.

**The first deployment failed twice.** The newest Gradio and the pinned `transformers` need different versions of the same library, and the server came with a `protobuf` too old for the tokenizer. Both limits are now written down in the package.
