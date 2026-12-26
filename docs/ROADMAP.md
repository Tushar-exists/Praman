# Roadmap

In order. Each step leaves something that works.

## Done
- API: projects with keys, documents, ask, tests, report, request log, verdicts
- Five search methods, chosen automatically for each project
- Test questions written from your documents, or added by hand
- Dashboard: Accuracy, Ask, Documents, Tests, API
- A sample project that works while the server sleeps

## 1. Go live
- [ ] Raise the sample score. The first run with the real models, in the `Sample` job on 26 December 2026, was **14 right, 1 missed, 4 wrong** out of 19 held-out questions. It chose plain hybrid search. Fix the pipeline, not the test. What to look at first:
  - **Hindi.** Only 1 of the 3 Hindi questions was right. The passage is often found, and the reading model then marks the wrong words
  - **Reranking puts the right passage first more often (83% against 75%) but answers fewer questions right (68% against 74%).** So the reading step is the weak link, not the search
  - **Guesses.** "Which company bought Kavach?" got "Indian Railways". The written style may refuse better, so measure it
  - 19 questions is a small test. One question is worth 5 points, so don't trust a small gain
- [ ] Try the language model. `Writer` has only been tested with stand-ins, because nothing here had a GPU. Check written answers, citations and "Write a test for me" with the real model
- [ ] Merge `rag-api` into `main`. This replaces the live site
- [ ] Put the merge commit in `space/requirements.txt`, then upload the three files in `space/` to the Hugging Face Space
- [ ] On the live site: create a project, upload a PDF, write a test, run it, ask in both styles
- [ ] Set `weak_below` and `answer_above` in `Settings` from the "Tuned:" line of the latest `Report` job. They are the defaults for projects that have no test yet

## 2. Activity page
The API is ready: `GET /v1/requests` and `POST /v1/requests/{id}/verdict`.
- [ ] A page that lists questions, answers and time taken, with "right" and "wrong" buttons
- [ ] Refused questions first: they show which document is missing
- [ ] On Accuracy, a second number from real use: "Your users say 41 of 44"
- [ ] "Add to test" on any request, so a real mistake becomes a permanent check

## 3. Answers worth paying for
- [ ] Score the written style too, not only the quote. The report should say which style it measured
- [ ] Rewrite the question when the first search is weak, then search again. Keep it only if the report shows a gain
- [ ] Tables and headings in PDFs. Today they become plain lines of text
- [ ] Follow-up questions ("and for managers?")
- [ ] Stream written answers

## 4. A real service
- [ ] Accounts, and more than one key for each project. Keys that can be revoked
- [ ] Postgres with pgvector, and files in object storage. `store.py` and `index.py` are the only files that need to know
- [ ] A queue for uploads and test runs, with progress. Today they finish inside the request
- [ ] Webhook or email when a new document lowers the score
- [ ] Usage limits per project, and cost per answer on the dashboard
- [ ] Python and JavaScript clients
- [ ] A cloud deployment with a health check, backups and a tested restore

## Not planned
- A visual workflow builder. Other products do it well, and it isn't what makes this one different
- Hundreds of connectors. Files and an API first
