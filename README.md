# Lingo — Telegram language-learning Mini App

Monorepo, built phase by phase. **Current phase: 0 — prompt evaluation.**

```
backend/
  prompts/          the five system prompts (*.txt) + their user-message templates (*.user.txt)
  settings.json     models, max_tokens, strong_model_pairs, pricing, limits, voices (no secrets)
  app/settings.py   loads settings.json + secrets from env / .env
  app/llm/          Claude client: prompt caching, NDJSON streaming, validate + retry once
  tests/
evals/
  topics.json       10 test topics (some typed with typos, on purpose)
  run.py            runs normalise → word pack → story for topics × levels × pairs
  rate.html         native-speaker rating page (translation, level fit, naturalness, 1–5)
  report.py         averages, story coverage, latency, cost; flags pairs < 4
```

`frontend/` and `bot/` arrive in Phases 1 and 3.

## Setup (Windows, PowerShell)

```powershell
cd C:\Users\user\lingo-app
python -m venv backend\.venv
backend\.venv\Scripts\python -m pip install -e "backend[dev]"
copy .env.example .env      # then paste your ANTHROPIC_API_KEY into .env
```

## Phase 0 workflow

1. **Generate:** `backend\.venv\Scripts\python evals\run.py`
   (`--mock` runs without the API; `--topics 2 --levels A1-A2` for a cheap first try.)
   Output: `evals\runs\<run_id>\results.json`.
2. **Rate:** serve the evals folder and open the page:
   `backend\.venv\Scripts\python -m http.server 8765 --directory evals`, then
   `http://127.0.0.1:8765/rate.html?results=runs/<run_id>/results.json`.
   (Or open `rate.html` directly and use *Load results.json*.) Ratings autosave in the
   browser; *Save ratings JSON* downloads a file. Put it into the run folder.
3. **Report:** `backend\.venv\Scripts\python evals\report.py evals\runs\<run_id>`
   writes `report.md`. With `--apply`, pairs averaging under 4 are added to
   `strong_model_pairs` in `backend/settings.json`; then re-run those pairs
   (`run.py --pairs "German->English"`) to rate the Sonnet output.

## Checks

```powershell
cd backend
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check . ..\evals
.venv\Scripts\python -m mypy app
```

## Model call rules (all phases)

- Model ids, `max_tokens`, per-model request params and prices live in `backend/settings.json`.
- Default model `claude-haiku-5-5`; pairs in `strong_model_pairs` use `claude-sonnet-5-5`
  for packs and stories. Sonnet requests opt into server-side refusal fallback.
- Thinking is off for both models (`disabled` on Haiku, `between_tools` on Sonnet), because
  `max_tokens` includes thinking and the 150–4000 token budgets and the < 2 s
  first-card target leave no room for it.
- System prompts are sent with `cache_control`; all variables go in the user message.
  Note: `normalise.txt`, `gloss.txt` and `sentence_feedback.txt` are under the 512-token
  minimum, so those calls do not actually get a cache hit.
- Streams are split on newlines; each line is validated with pydantic and forwarded at once.
  On an invalid line, a wrong item count, or truncation, the call is retried once with the
  error appended; consumers get a `Reset` event and must discard earlier lines.
  A second failure ends with `Failed`.
- One log record per AI call (user id, endpoint, model, tokens, cache hit/miss, latency,
  cost). Message text is never logged.
