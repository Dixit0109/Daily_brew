# Session Conversation Summaries (`ai-logs/`)

Chronological summary of human prompts and verified engineering outcomes from the original Antigravity session log ([antigravity-session-transcript.jsonl](antigravity-session-transcript.jsonl)).

---

### 1. Initial Build — Part B & Part A Core Architecture
- **User Prompt:** Requested building the complete, submission-ready **Daily Brew** application covering Part B (Brew Buddy AI + BM25 benchmark) and Part A (JSON-driven product pages + date-gated offer banner) using Python, Flask, HTML, CSS, vanilla JS, JSON, BM25, and Gemini API.
- **Outcome & Evidence:**
  - Created `kb/kb-001.txt`–`kb-017.txt` (exact 5 assignment entries + 12 additional entries).
  - Implemented `baseline.py` (full KB), `optimized.py` (BM25 top-3 retrieval with Hinglish/medical `SYNONYM_MAP`), `evaluate.py`, `eval/questions.txt` (15 questions), and `eval/expected.md`.
  - Built Flask app (`app.py`), product JSONs (`classic-cold-brew.json`, `hazelnut-cold-brew.json`), `offer.json`, reusable `templates/product.html`, and 13 automated unit tests in `tests/test_daily_brew.py` (`13/13 passed`).
  - Installed Python `3.12.10` locally and verified all routes returned HTTP `200` (and `503` JSON when `GEMINI_API_KEY` is missing).

### 2. Local Execution (`"run project"` / `"run the project"`)
- **User Prompt:** Short requests to start and run the local web server.
- **Outcome & Evidence:**
  - Launched `app.py` outside the sandbox (`http://127.0.0.1:5000`) so all routes (`/`, `/products/classic-cold-brew`, `/products/hazelnut-cold-brew`, `/brew-buddy`, `/evaluation`) were reachable in the user's browser.

### 3. Portability Across Laptops (`"make a docker file to run this project in another laptop"`)
- **User Prompt:** Asked for a Docker setup to run the project cleanly on another laptop.
- **Outcome & Evidence:**
  - Added `Dockerfile` (`python:3.12-slim`, port `5000`, `FLASK_HOST=0.0.0.0`) and `.dockerignore` (excluding `.venv/`, `.env`, `__pycache__/`, `.git/`).
  - Updated `app.py` to read `FLASK_HOST`, `PORT`, and `FLASK_DEBUG` from environment variables.
  - Updated `README.md` with `docker build` / `docker run --env-file .env` instructions and re-verified `13/13` unit tests pass.

### 4. Frontend Redesign (`"make frontend like this you make it so simple"` + 4 Reference Screenshots)
- **User Prompt:** Shared 4 UI reference screenshots to upgrade the overly minimal initial layout.
- **Outcome & Evidence:**
  - Redesigned `templates/base.html`, `home.html`, `product.html`, `brew_buddy.html`, `evaluation.html`, `static/css/style.css`, and `static/js/{product.js,brew_buddy.js,evaluation.js}`.
  - Added custom studio SVG illustrations in `static/images/` (`hero-trio.svg`, `iced-cold-brew-glass.svg`, `craft-beans.svg`, `craft-steep.svg`, `craft-pour.svg`, plus upgraded bottle SVGs) after the image-generation subagent hit backend `500`/`403` errors.
  - Re-verified `13/13` unit tests and HTTP `200` responses across all templates and assets.

### 5. Sharing & GitHub Setup (`"i want send this to my friend how ??"` → `"put the project in my repo"`)
- **User Prompt:** Shared screenshot of private GitHub repository `https://github.com/Dixit0109/Daily_brew` and asked to push the project.
- **Outcome & Evidence:**
  - Installed Git `2.56.1.2`, initialized local repo on `main`, committed 57 files (`f7ace64`), completed GitHub device-code OAuth (`0DFD-F107`), merged initial commit cleanly, and pushed (`cf6037e`).
  - Verified `.env` and `.venv/` remained excluded via `.gitignore`.

### 6. Live API Troubleshooting (`"error in api key"` + Screenshot)
- **User Prompt:** Reported an error on `/brew-buddy` and provided a screenshot + API key.
- **Outcome & Evidence:**
  - Diagnosed from screenshot that authentication succeeded, and Google rejected the deprecated `models/gemini-2.5-flash-lite` model with `404 NOT_FOUND`, recommending `models/gemini-3.5-flash-lite`.
  - Updated `.env`, `.env.example`, `config.py`, `README.md`, and `AGENTS.md` to `gemini-3.5-flash-lite` (`$0.30`/1M input, `$2.50`/1M output), updated `llm_client.py` to count `thoughts_token_count`, verified live (`361 in / 46 out`), and restarted Flask (subsequent user chat requests logged `POST /api/chat 200`).

### 7. Full Assignment Audit, Real Benchmark & Repo Sync (`"run the project and see the project as per this pdf..."`)
- **User Prompt:** Attached `assignment.pdf`, asked to audit all requirements, complete any gaps, run the project, and update the GitHub repo (`"if all done update in github repo"`).
- **Outcome & Evidence:**
  - Added `429` / `503` exponential-backoff retry handling in `llm_client.py`.
  - Executed `python evaluate.py` on all 15 questions (`results_baseline.json` and `results_optimized.json`): **72.6% input token reduction** (`1278.9` → `349.9`), **53.6% cost reduction** (`₹41.94` → `₹19.45` per 1,000 queries), and **28.1% latency reduction** (`6.79s` → `4.88s`).
  - Manually reviewed and scored all 15 baseline + 15 optimized answers in `eval/manual_eval.json` (`15/15` vs `15/15`), updated `eval/comparison.md` and `README.md`, re-ran `13/13` unit tests, and pushed commit `c232e59` to `https://github.com/Dixit0109/Daily_brew`.
