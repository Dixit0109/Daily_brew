"""Central configuration for Daily Brew (Part A & Part B)."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

KB_DIR = BASE_DIR / "kb"
EVAL_DIR = BASE_DIR / "eval"
DATA_DIR = BASE_DIR / "data"
PRODUCTS_DIR = DATA_DIR / "products"
OFFER_FILE = DATA_DIR / "offer.json"

QUESTIONS_FILE = EVAL_DIR / "questions.txt"
EXPECTED_FILE = EVAL_DIR / "expected.md"
MANUAL_EVAL_FILE = EVAL_DIR / "manual_eval.json"
COMPARISON_FILE = EVAL_DIR / "comparison.md"
RESULTS_BASELINE_FILE = BASE_DIR / "results_baseline.json"
RESULTS_OPTIMIZED_FILE = BASE_DIR / "results_optimized.json"

# LLM & Retrieval settings
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
TOP_K_KB = int(os.getenv("TOP_K_KB", "3"))

# Pricing settings (Gemini 3.5 Flash-Lite official pricing: $0.30/1M input, $2.50/1M output)
# Source: https://ai.google.dev/gemini-api/docs/pricing
INPUT_PRICE_PER_1M_USD = float(os.getenv("INPUT_PRICE_PER_1M_USD", "0.30"))
OUTPUT_PRICE_PER_1M_USD = float(os.getenv("OUTPUT_PRICE_PER_1M_USD", "2.50"))
USD_TO_INR = float(os.getenv("USD_TO_INR", "86.0"))
