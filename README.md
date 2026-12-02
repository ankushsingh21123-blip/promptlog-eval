# promptlog-eval

Small Python toolkit for the checks an AI Engineering intern writes around LLM calls:

- `check_answer`: flags empty, too-long, keyword-missing and unsafe answers.
- `call_with_budget`: time limit, capped retries, prompt-size cap.
- `run_suite` / `summarize`: pass count, failure rate, median and p95 latency.
- `PromptLog`: a record of every prompt version and what it changed.

The model is injected. Tests and the public demo use `FakeModel`, a scripted stand-in, so no API key or cost is involved. It has not been run against a real model.

Run tests: `python -m unittest -v` (10 tests). Demo: `/` and `/api/runs` on Vercel Hobby.
