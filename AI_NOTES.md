# AI Collaboration Notes (`AI_NOTES.md`)

**Project:** Daily Brew (Part A: JSON-Driven Product Pages + Offer Banner · Part B: Brew Buddy BM25 Optimization & Benchmark)  
**AI Tool Used:** Google Antigravity (with Gemini model)  
**Verified Baseline vs. Optimized Benchmark (`gemini-3.5-flash-lite`, 15 questions):**
- **Input tokens:** `1278.9` → `349.9` (**72.6% reduction**)
- **Est. cost per 1,000 queries:** `₹41.94` → `₹19.45` (**53.6% reduction**)
- **Avg latency:** `6.79s` → `4.88s` (**28.1% faster**)
- **Quality:** `15/15` good answers for both Baseline and Optimized (`eval/manual_eval.json`)

---

## 3 Places Where the AI Got Something Wrong or Sub-Optimal (and How It Was Caught & Fixed)

### 1. Deprecated Default Model (`gemini-2.5-flash-lite` → `404 NOT_FOUND`)
- **What happened:** The AI initially configured `GEMINI_MODEL=gemini-2.5-flash-lite` (with `$0.10`/`$0.40` per 1M token pricing) in `config.py` and `.env.example`.
- **How it was caught:** When testing `/brew-buddy` live in the browser with a real Gemini API key, the backend returned `404 NOT_FOUND`: `models/gemini-2.5-flash-lite is no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite`.
- **How it was fixed:** Updated `GEMINI_MODEL` to `gemini-3.5-flash-lite` and pricing to `$0.30` input / `$2.50` output per 1M tokens across `.env`, `.env.example`, `config.py`, `README.md`, and `AGENTS.md`. Also updated `llm_client.py` to include `thoughts_token_count` alongside `candidates_token_count` in `output_tokens`, then verified live (`361 in / 46 out`).

### 2. Loopback-Only Flask Binding (`127.0.0.1`) & Missing `429` Rate-Limit Retries
- **What happened:** `app.py` originally hardcoded `app.run(debug=True, host="127.0.0.1", port=5000)`, which prevents Docker port forwarding (`-p 5000:5000`) from working on another laptop. Separately, `llm_client.py` called the Gemini API without retry handling for transient `429` / `RESOURCE_EXHAUSTED` / `503` responses before running the 30-request evaluation suite.
- **How it was caught:** Caught the loopback host issue while adding `Dockerfile` for cross-laptop deployment, and caught the missing retry guard during the pre-benchmark audit against `assignment.pdf`.
- **How it was fixed:** Parameterized `FLASK_HOST` (default `127.0.0.1` locally, overridden to `0.0.0.0` in `Dockerfile`), `PORT`, and `FLASK_DEBUG` in `app.py`, and added exponential-backoff retry handling (up to 3 retries on `429`/`RESOURCE_EXHAUSTED`/`503`) in `llm_client.py` before running `evaluate.py`.

### 3. Hinglish Tone Bleed-Over on an English Query (Eval Q6)
- **What happened:** In `results_optimized.json` (Question 6: *"Is there any active promo code for a discount on cold brew 6-packs?"*), the shared English/Hinglish system instruction caused the BM25-optimized model to open an English response with `"Haanji! You can use the code **BREW15** at checkout..."`.
- **How it was caught:** Caught during manual line-by-line review of all 15 baseline and 15 optimized responses against `eval/expected.md`.
- **How it was fixed / documented:** Because the promo code (`BREW15`), discount (`15% off`), eligibility (`cold brew 6-packs`), and single-code rule were all accurate, it passed functional grading (`15/15`), and the tone bleed-over was explicitly flagged in `eval/manual_eval.json` and `eval/manual_eval_sheet.md` so future prompt iterations can enforce strict language matching (`reply in English for English queries, Hinglish for Hinglish queries`).

---

## 1 Independent Decision Made Against the AI's Suggestion (and Why)

- **AI's initial approach:** The AI initially delivered a plain, utilitarian wireframe-style frontend across all four routes (`Home`, `Products`, `Brew Buddy`, and `Evaluation Results`) to prioritize minimal code and speed.
- **Human decision:** Rejected the overly basic UI (`"make frontend like this you make it so simple"`) and directed the AI using four visual reference screenshots:
  1. Editorial hero + interactive dark-roast cold brew carousel + craft mosaic (`Home`).
  2. Tasting dot-meters and circular flavour notes (`Products`).
  3. Dark roasted-gradient smartphone mockup (`Brew Buddy`).
  4. SaaS analytics card + SVG charts (`Evaluation Results`).
- **Why:** A D2C coffee brand's product page (Part A) and internal evaluation dashboard (Part B) are evaluated on usability, mobile-first craft (`375px`), and clarity—not just bare HTML tables—and the upgraded UI achieved brand-ready polish while keeping all product data JSON-driven and zero external UI frameworks. *(Additionally, during live UI verification, the user took manual control of the browser session to verify `/brew-buddy` and product pages firsthand.)*

---

## Key Lessons Learned

1. **Always verify live model IDs and API responses early:** Deprecated model names (`gemini-2.5-flash-lite`) only surface against real endpoints, not mocked unit tests.
2. **Keep mocks strictly for unit tests:** Running the real 30-call benchmark (`evaluate.py`) revealed both actual token savings (`72.6%`) and subtle prompt behavior (like `"Haanji!"` tone bleed-over) that mocked tests cannot catch.
3. **Design for portability and security from the start:** Separating `.env` from `.env.example`, parameterizing `FLASK_HOST`, adding `.dockerignore`, and redacting credentials before archiving `ai-logs/` prevents accidental secret leaks when sharing via GitHub.
4. **Prompt-driven visual iteration works best with concrete references:** Pairing concise instructions with visual layout references dramatically improved frontend quality without complicating the Python/Flask backend.
