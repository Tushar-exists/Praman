# Roadmap

In order. Each step leaves something that works.

## Done
- API: projects with keys, documents, ask, tests, report, request log, verdicts
- Five search methods, chosen automatically for each project
- Test questions written from your documents, or added by hand
- Dashboard: Accuracy, Ask, Documents, API
- The dial: a limit on wrong answers, with an honest upper bound
- A sample project that works while the server sleeps

## 1. Go live
- [x] Compare models for the reading step and keep the best one
- [ ] A test from a real regulator: index its rules, ask the questions from its official FAQ, and never index the FAQ
- [ ] Make the limit on wrong answers hold. At 10% the benchmark gives 14%. Try a second model that checks each answer against its passage
- [x] Try the language model. `Writer` has only been tested with stand-ins, because nothing here had a GPU. Check written answers, citations and "Write a test for me" with the real model
- [x] Merge `rag-api` into `main`. This replaces the live site
- [x] Put the merge commit in `space/requirements.txt`, then upload the three files in `space/` to the Hugging Face Space
- [x] On the live site: create a project, upload a PDF, write a test, run it, ask in both styles
- [x] Set `weak_below` and `answer_above` in `Settings` from the "Tuned:" line of the latest `Report` job. They are the defaults for projects that have no test yet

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
