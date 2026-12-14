# Daily Brew — Brew Buddy AI & Product Showcase

A clean, modular D2C coffee web application and AI customer support benchmark built with **Python, Flask, HTML, CSS, vanilla JavaScript, JSON, BM25, and the Gemini API**.

Implements **Part B (Brew Buddy AI Assistant + Benchmark)** and **Part A (Reusable Product Page + Date-Gated Offer Banner)**.

---

## Quick Start (Under 5 Minutes)

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables (never commit .env)
copy .env.example .env
# Edit .env and set GEMINI_API_KEY=<your_key>

# 4. Run automated unit tests (mocked API calls, ₹0 spend)
python -m unittest discover -s tests -v

# 5. Start the web application
python app.py
```

Open `http://127.0.0.1:5000` in your browser to explore:
- `/` — Home
- `/products/classic-cold-brew` and `/products/hazelnut-cold-brew` — Product pages rendered from JSON
- `/brew-buddy` — Interactive Brew Buddy chat (uses BM25 optimized backend)
- `/evaluation` — Evaluation dashboard reading `results_baseline.json` and `results_optimized.json`

### Run with Docker (Any Laptop)

```bash
# 1. Create your .env file from .env.example and set GEMINI_API_KEY
cp .env.example .env

# 2. Build the Docker image
docker build -t daily-brew .

# 3. Run the container (passes .env at runtime without baking secrets into the image)
docker run --rm -p 5000:5000 --env-file .env daily-brew

# Optional: run tests or evaluation inside the container
docker run --rm daily-brew python -m unittest discover -s tests -v
docker run --rm --env-file .env -v "$(pwd):/app" daily-brew python evaluate.py
```

---

## Architecture

```text
daily-brew/
├── app.py                  # Flask routes (/ , /products/<slug>, /brew-buddy, /api/chat, /evaluation)
├── config.py               # Model, pricing, USD/INR rate, and file path configuration
├── llm_client.py           # Shared Gemini API client, missing-key validation, and cost math
├── baseline.py             # Starter baseline: sends all 17 KB entries on every query
├── optimized.py            # BM25 top-3 retrieval + Hinglish/medical keyword normalization
├── evaluate.py             # Runs both versions on 15 questions, logs tokens/latency/cost
├── kb/                     # 17 knowledge base entries (kb-001..kb-005 exact + 12 additional)
├── eval/
│   ├── questions.txt       # 15 evaluation questions (normal, medical, Hinglish, angry, off-topic, unknown)
│   ├── expected.md         # Ground-truth answer criteria
│   ├── manual_eval_sheet.md# Printable/editable sheet for human good/bad scoring
│   ├── manual_eval.json    # Structured scoring file read by evaluate.py & /evaluation
│   └── comparison.md       # Auto-generated comparison summary
├── data/
│   ├── offer.json          # Offer banner text, promo code, start_date, end_date
│   └── products/           # classic-cold-brew.json & hazelnut-cold-brew.json
├── templates/              # base.html, home.html, product.html, brew_buddy.html, evaluation.html
├── static/                 # Mobile-first CSS (375px+), vanilla JS, and product SVG images
└── tests/                  # Automated unit tests
```

---

## Implementation Decisions (Part B)

- **Why BM25 Retrieval (`optimized.py`):**
  - **Zero extra API calls or vector DB overhead:** Pure-Python `rank_bm25.BM25Okapi` indexes all 17 KB files in milliseconds at startup, keeping latency low and architecture simple.
  - **Fair model comparison:** Both `baseline.py` and `optimized.py` call the exact same low-cost Gemini model (`gemini-2.5-flash-lite` by default), isolating the savings from sending 2–3 relevant entries instead of the entire KB.
  - **Hinglish & medical safety recall:** A lightweight `SYNONYM_MAP` expands Hinglish terms (e.g., `kitne din chalega`, `rakhein`, `mera`, `dawai`, `dil`) and health keywords (`blood pressure`, `pregnant`) so `kb-001`, `kb-003`, and `kb-004` are reliably retrieved in the top 3.
  - **Zero-match off-topic handling:** If all BM25 scores are `0` (e.g., IPL trivia), no KB entries are injected into the prompt, minimizing input tokens while instructing Brew Buddy to politely decline.

---

## Evaluation Results (Pending Real Run)

> **Status:** **Pending** — Paid API evaluation has not been executed yet so no numbers are fabricated.

To run the real benchmark (30 total Gemini API calls: 15 baseline + 15 optimized, estimated total cost **< ₹1** on `gemini-2.5-flash-lite`, well below the ₹200 budget):

```bash
python evaluate.py
```

After inspecting `results_baseline.json` and `results_optimized.json` against `eval/expected.md`, record your `good`/`bad` verdicts in `eval/manual_eval.json` and update `eval/comparison.md`:

```bash
python evaluate.py --summarize
```

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---|---:|---:|---:|---:|---:|
| Baseline | Pending | Pending | Pending | Pending | Pending |
| Optimized (BM25) | Pending | Pending | Pending | Pending | Pending |

- **Input token reduction:** Pending
- **Estimated API cost reduction:** Pending

---

## Cost Formula & Pricing Source

All cost figures are calculated in `llm_client.py` using configurable values from `.env` / `config.py`:

```text
Cost per query (USD) = (input_tokens / 1,000,000) * INPUT_PRICE_PER_1M_USD
                     + (output_tokens / 1,000,000) * OUTPUT_PRICE_PER_1M_USD

Cost per query (INR) = Cost per query (USD) * USD_TO_INR
Est. cost per 1,000 questions (INR) = Average cost per query (INR) * 1,000
```

- **Default Model:** `gemini-2.5-flash-lite`
- **Default Pricing:** `$0.10` per 1M input tokens, `$0.40` per 1M output tokens
- **Default Exchange Rate:** `1 USD = ₹86.0` (configurable via `USD_TO_INR`)
- **Pricing Source:** Official Google Gemini API pricing (<https://ai.google.dev/gemini-api/docs/pricing>)

---

## Bonus: Supporting a Second Country (Dubai / UAE Expansion)

To launch in Dubai (AED pricing, UAE delivery timelines, English/Arabic support) without copy-pasting code or templates:

1. **Country Config Directory (`config/markets/{in,ae}.json`):** Store currency symbol (`₹` vs `AED`), shipping SLAs, COD rules, and active offer file paths per market, selected via URL prefix (`/in/`, `/ae/`), domain, or `?market=ae`.
2. **Scoped Knowledge Base (`kb/shared/` + `kb/{in,ae}/`):** Keep universal entries (brewing ratios, caffeine, storage, health-safety) in `kb/shared/` and country-specific entries (delivery times, prices, offers) in `kb/ae/`. `KBRetriever` simply loads `shared + market`.
3. **Localized Product & UI Strings:** Add `prices: {"in": ..., "ae": ...}` or market-specific JSON overrides plus `lang="ar"` with `dir="rtl"` CSS support on `<html>` for Arabic customers.

---

## Bonus: Safe Product-Page Deployment, Preview, Testing & Rollback

1. **Preview:** Deploy changes to a staging/preview environment (or feature branch preview URL) reading from a staging `data/offer.json` and `data/products/*.json`.
2. **Automated & Visual Checks:** Run `python -m unittest discover -s tests -v` (validates JSON schema rendering, 404 handling, and offer banner date boundaries), verify layout at `375px` mobile and desktop viewports, and test edge dates (day before start, end date, day after end).
3. **Safe Release:** Serve `data/products/*.json` and `data/offer.json` behind versioned static/config releases or a feature flag so product copy or promo banners can be toggled without a code redeploy.
4. **Rollback:** If an offer banner or product edit breaks layout or pricing, revert the single JSON commit (`git revert <sha>`) or re-deploy the previous tagged release, restoring the prior JSON/template state in seconds.

---

## What I Would Build Next (With Another Week)

1. **Semantic + BM25 Hybrid Retrieval:** Combine BM25 keyword precision with lightweight embeddings (RRF fusion) for paraphrased queries without expanding the synonym map manually.
2. **Exact-Match / Normalized Query Cache:** Cache high-frequency FAQs (e.g., storage, brewing ratio) to serve repeat questions in <5 ms with zero LLM tokens.
3. **Deterministic Order-Status Short-Circuit:** Detect order tracking questions without an order number and reply via a template, saving 100% of LLM calls on un-ticketed status inquiries.
4. **Automated LLM-as-a-Judge + Regression CI:** Run `eval/questions.txt` in CI against expected rubrics whenever `kb/` entries change.
