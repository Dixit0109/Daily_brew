"""app.py: Flask web application for Daily Brew (Part A + Part B)."""

from datetime import date
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

import config
import evaluate
from llm_client import MissingAPIKeyError
import optimized

app = Flask(__name__)

SUGGESTED_QUESTIONS = [
    "How long does Daily Brew cold brew last after opening?",
    "How do I make cold brew at home?",
    "Is it okay to drink cold brew during pregnancy?",
    "My order hasn't arrived yet. Can you check?",
    "Cold brew kholne ke baad kitne din chalega?",
    "Is there any active promo code right now?",
]


def load_all_products(products_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load all product JSON files from data/products/."""
    directory = products_dir or config.PRODUCTS_DIR
    products: List[Dict[str, Any]] = []
    if not directory.exists():
        return products
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        products.append(data)
    return products


def load_product_by_slug(slug: str, products_dir: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    """Load a single product JSON by slug."""
    directory = products_dir or config.PRODUCTS_DIR
    path = directory / f"{slug}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def get_active_offer(
    offer_path: Optional[Path] = None,
    current_date: Optional[date] = None,
) -> Optional[Dict[str, Any]]:
    """Return offer config if current_date falls within [start_date, end_date], else None."""
    path = offer_path or config.OFFER_FILE
    if not path.exists():
        return None
    offer = json.loads(path.read_text(encoding="utf-8"))
    start_str = offer.get("start_date")
    end_str = offer.get("end_date")
    if not start_str or not end_str:
        return None

    today = current_date or date.today()
    start_date = date.fromisoformat(start_str)
    end_date = date.fromisoformat(end_str)
    if start_date <= today <= end_date:
        return offer
    return None


@app.context_processor
def inject_global_context() -> Dict[str, Any]:
    """Provide active offer banner and product list to all templates."""
    return {
        "active_offer": get_active_offer(),
        "nav_products": load_all_products(),
    }


@app.route("/")
def home():
    products = load_all_products()
    return render_template("home.html", products=products)


@app.route("/products")
def products_index():
    products = load_all_products()
    if not products:
        abort(404)
    return redirect(url_for("product_detail", slug=products[0]["slug"]))


@app.route("/products/<slug>")
def product_detail(slug: str):
    product = load_product_by_slug(slug)
    if not product:
        abort(404)
    all_products = load_all_products()
    return render_template("product.html", product=product, all_products=all_products)


@app.route("/brew-buddy")
def brew_buddy():
    return render_template(
        "brew_buddy.html",
        suggested_questions=SUGGESTED_QUESTIONS,
        model_name=config.GEMINI_MODEL,
    )


@app.route("/api/chat", methods=["POST"])
def api_chat():
    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message", "")).strip()
    if not message:
        return jsonify({"error": "Please enter a question for Brew Buddy."}), 400
    if len(message) > 1000:
        return jsonify({"error": "Message is too long (max 1,000 characters)."}), 400

    try:
        result = optimized.answer(message)
        return jsonify(result), 200
    except MissingAPIKeyError as exc:
        return jsonify({"error": str(exc)}), 503
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Brew Buddy could not reach the AI service: {exc}"}), 502


@app.route("/evaluation")
def evaluation_dashboard():
    baseline_records = evaluate.load_json_if_exists(config.RESULTS_BASELINE_FILE)
    optimized_records = evaluate.load_json_if_exists(config.RESULTS_OPTIMIZED_FILE)
    manual_eval = evaluate.load_json_if_exists(config.MANUAL_EVAL_FILE)
    summary = evaluate.build_comparison_summary(
        baseline_records=baseline_records,
        optimized_records=optimized_records,
        manual_eval=manual_eval,
    )

    rows = []
    if baseline_records and optimized_records:
        scores_by_id = {
            s["id"]: s for s in (manual_eval or {}).get("scores", [])
        }
        for idx, (b_item, o_item) in enumerate(zip(baseline_records, optimized_records), start=1):
            score_entry = scores_by_id.get(idx, {})
            rows.append(
                {
                    "id": idx,
                    "question": b_item.get("question", ""),
                    "baseline": b_item,
                    "optimized": o_item,
                    "baseline_verdict": score_entry.get("baseline") or "Pending",
                    "optimized_verdict": score_entry.get("optimized") or "Pending",
                }
            )

    return render_template("evaluation.html", summary=summary, rows=rows)


if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    app.run(debug=debug, host=host, port=port)
