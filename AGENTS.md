# AGENTS.md — Project Instructions for Daily Brew

## Project Overview
Daily Brew is a submission-ready D2C coffee web application implementing:
- **Part B (Brew Buddy AI Assistant):** Compares a naive full-knowledge-base baseline (`baseline.py`) against a BM25 top-K retrieval version (`optimized.py`) using the Gemini API (`gemini-2.5-flash-lite` by default).
- **Part A (Product Page + Offer Banner):** Data-driven product pages rendered from separate JSON files (`data/products/*.json`) through a single reusable template (`templates/product.html`), paired with a date-gated offer banner (`data/offer.json`).

## Architecture
- `config.py`: Loads `.env` and exposes paths, `GEMINI_MODEL`, `TOP_K_KB`, pricing (`INPUT_PRICE_PER_1M_USD`, `OUTPUT_PRICE_PER_1M_USD`), and `USD_TO_INR`.
- `llm_client.py`: Shared Gemini API wrapper (`google-genai`), missing API key validation, and cost calculation helper.
- `baseline.py`: Preserves the starter code (`load_kb`, `SYSTEM_PROMPT`, `call_llm`, `answer`) and sends the entire `kb/` directory on every query.
- `optimized.py`: Parses `kb/*.txt`, builds a BM25 index (`rank_bm25.BM25Okapi`) with English/Hinglish/medical keyword normalization, and sends only the top 2–3 matching KB entries.
- `evaluate.py`: Runs both versions against `eval/questions.txt` (15 questions), records actual token counts/latency/cost to `results_baseline.json` and `results_optimized.json`, and builds `eval/comparison.md`.
- `app.py`: Flask server exposing `/`, `/products/<slug>`, `/brew-buddy`, `/api/chat`, and `/evaluation`.
- `templates/` & `static/`: Mobile-first (375px+) cream/brown/beige/muted-green UI with vanilla JS.

## Coding Conventions
- Keep functions small, single-purpose, and beginner-friendly.
- Do not duplicate cost calculation, KB loading, or offer-date logic across files.
- Never hardcode product details in HTML templates; read from `data/products/*.json`.
- Never commit `.env` or real API keys.
- Never fabricate API responses, token counts, evaluation results, or AI session logs.
- Mock LLM calls only inside automated unit tests (`tests/test_daily_brew.py`), never for final benchmark results.

## Common Commands
- Install dependencies: `pip install -r requirements.txt`
- Run unit tests: `python -m unittest discover -s tests -v`
- Run web server: `python app.py`
- Run paid API evaluation (requires `GEMINI_API_KEY` in `.env`): `python evaluate.py`
- Recompute comparison summary after manual scoring: `python evaluate.py --summarize`
