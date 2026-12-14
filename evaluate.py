"""evaluate.py: Run baseline vs BM25 optimized Brew Buddy on eval/questions.txt.

Records actual Gemini token usage, response latency, estimated cost (USD/INR),
and generated answers into results_baseline.json and results_optimized.json.
Also generates eval/comparison.md without fabricating unavailable metrics.
"""

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import baseline
import config
import optimized
from llm_client import calculate_cost


def load_questions(path: Optional[Path] = None) -> List[str]:
    """Load non-empty evaluation questions from eval/questions.txt."""
    q_path = path or config.QUESTIONS_FILE
    with open(q_path, encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def load_json_if_exists(path: Path) -> Optional[Any]:
    """Return parsed JSON if file exists and is non-empty, else None."""
    if not path.exists():
        return None
    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        return None
    return json.loads(raw)


def enrich_with_cost(records: List[dict]) -> List[dict]:
    """Attach estimated_cost_usd and estimated_cost_inr to each result record."""
    enriched = []
    for item in records:
        cost = calculate_cost(
            int(item.get("input_tokens", 0)),
            int(item.get("output_tokens", 0)),
        )
        updated = dict(item)
        updated["estimated_cost_usd"] = cost["cost_usd"]
        updated["estimated_cost_inr"] = cost["cost_inr"]
        enriched.append(updated)
    return enriched


def summarize_version(records: Optional[List[dict]], good_count: Optional[int]) -> Optional[Dict[str, Any]]:
    """Compute averages and per-1,000-question cost for a single assistant version."""
    if not records:
        return None
    n = len(records)
    avg_in = sum(r.get("input_tokens", 0) for r in records) / n
    avg_out = sum(r.get("output_tokens", 0) for r in records) / n
    avg_lat = sum(r.get("latency_s", 0.0) for r in records) / n
    avg_cost_inr = sum(
        calculate_cost(r.get("input_tokens", 0), r.get("output_tokens", 0))["cost_inr"]
        for r in records
    ) / n
    return {
        "count": n,
        "avg_input_tokens": round(avg_in, 1),
        "avg_output_tokens": round(avg_out, 1),
        "est_cost_per_1000_inr": round(avg_cost_inr * 1000, 2),
        "avg_latency_s": round(avg_lat, 2),
        "good_answers": good_count,
    }


def extract_manual_counts(manual_eval: Optional[dict]) -> tuple[Optional[int], Optional[int]]:
    """Count 'good' verdicts from eval/manual_eval.json if all 15 are scored."""
    if not manual_eval or "scores" not in manual_eval:
        return None, None
    scores = manual_eval["scores"]
    b_vals = [s.get("baseline") for s in scores if s.get("baseline") in ("good", "bad")]
    o_vals = [s.get("optimized") for s in scores if s.get("optimized") in ("good", "bad")]
    b_good = sum(1 for v in b_vals if v == "good") if len(b_vals) == len(scores) else None
    o_good = sum(1 for v in o_vals if v == "good") if len(o_vals) == len(scores) else None
    return b_good, o_good


def build_comparison_summary(
    baseline_records: Optional[List[dict]] = None,
    optimized_records: Optional[List[dict]] = None,
    manual_eval: Optional[dict] = None,
) -> Dict[str, Any]:
    """Build comparison metrics and percentage reductions from saved results."""
    b_records = baseline_records if baseline_records is not None else load_json_if_exists(config.RESULTS_BASELINE_FILE)
    o_records = optimized_records if optimized_records is not None else load_json_if_exists(config.RESULTS_OPTIMIZED_FILE)
    m_eval = manual_eval if manual_eval is not None else load_json_if_exists(config.MANUAL_EVAL_FILE)

    b_good, o_good = extract_manual_counts(m_eval)
    b_stats = summarize_version(b_records, b_good)
    o_stats = summarize_version(o_records, o_good)

    token_reduction_pct = None
    cost_reduction_pct = None
    if b_stats and o_stats:
        if b_stats["avg_input_tokens"] > 0:
            token_reduction_pct = round(
                ((b_stats["avg_input_tokens"] - o_stats["avg_input_tokens"]) / b_stats["avg_input_tokens"]) * 100,
                1,
            )
        if b_stats["est_cost_per_1000_inr"] > 0:
            cost_reduction_pct = round(
                ((b_stats["est_cost_per_1000_inr"] - o_stats["est_cost_per_1000_inr"]) / b_stats["est_cost_per_1000_inr"]) * 100,
                1,
            )

    return {
        "status": "completed" if (b_stats and o_stats) else "pending",
        "model": config.GEMINI_MODEL,
        "pricing": {
            "input_per_1m_usd": config.INPUT_PRICE_PER_1M_USD,
            "output_per_1m_usd": config.OUTPUT_PRICE_PER_1M_USD,
            "usd_to_inr": config.USD_TO_INR,
            "source": "https://ai.google.dev/gemini-api/docs/pricing",
        },
        "baseline": b_stats,
        "optimized": o_stats,
        "token_reduction_pct": token_reduction_pct,
        "cost_reduction_pct": cost_reduction_pct,
    }


def write_comparison_markdown(summary: Dict[str, Any], output_path: Optional[Path] = None) -> None:
    """Write eval/comparison.md reflecting real results or Pending status."""
    path = output_path or config.COMPARISON_FILE

    def fmt_row(label: str, stats: Optional[Dict[str, Any]]) -> str:
        if not stats:
            return f"| {label} | Pending | Pending | Pending | Pending | Pending |"
        good = f"{stats['good_answers']}/15" if stats["good_answers"] is not None else "Pending review"
        return (
            f"| {label} | {stats['avg_input_tokens']} | {stats['avg_output_tokens']} "
            f"| ₹{stats['est_cost_per_1000_inr']} | {stats['avg_latency_s']} | {good} |"
        )

    status_note = (
        f"Evaluated with `{summary['model']}`."
        if summary["status"] == "completed"
        else "Status: **Pending** — real API evaluation has not been run yet. Run `python evaluate.py`."
    )
    tok_red = f"{summary['token_reduction_pct']}%" if summary["token_reduction_pct"] is not None else "Pending"
    cost_red = f"{summary['cost_reduction_pct']}%" if summary["cost_reduction_pct"] is not None else "Pending"

    content = (
        "# Evaluation Comparison\n\n"
        f"{status_note}\n\n"
        "| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |\n"
        "|---|---:|---:|---:|---:|---:|\n"
        f"{fmt_row('Baseline', summary['baseline'])}\n"
        f"{fmt_row('Optimized (BM25)', summary['optimized'])}\n\n"
        f"- **Input token reduction:** {tok_red}\n"
        f"- **Estimated API cost reduction:** {cost_red}\n"
        f"- **Pricing config:** ${summary['pricing']['input_per_1m_usd']}/1M input, "
        f"${summary['pricing']['output_per_1m_usd']}/1M output, "
        f"USD/INR = {summary['pricing']['usd_to_inr']} "
        f"([Gemini API Pricing]({summary['pricing']['source']}))\n"
    )
    path.write_text(content, encoding="utf-8")


def run_evaluation() -> Dict[str, Any]:
    """Execute baseline and optimized assistants on all 15 questions and save results."""
    questions = load_questions()
    print(f"Running evaluation on {len(questions)} questions using model: {config.GEMINI_MODEL}")

    print("\n--- Running Baseline (Full KB) ---")
    baseline_results = []
    for idx, q in enumerate(questions, start=1):
        print(f"[Baseline {idx}/{len(questions)}] {q[:60]}...")
        baseline_results.append(baseline.answer(q))
    baseline_results = enrich_with_cost(baseline_results)
    config.RESULTS_BASELINE_FILE.write_text(
        json.dumps(baseline_results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n--- Running Optimized (BM25 Top-K) ---")
    optimized_results = []
    for idx, q in enumerate(questions, start=1):
        print(f"[Optimized {idx}/{len(questions)}] {q[:60]}...")
        optimized_results.append(optimized.answer(q))
    optimized_results = enrich_with_cost(optimized_results)
    config.RESULTS_OPTIMIZED_FILE.write_text(
        json.dumps(optimized_results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    summary = build_comparison_summary(baseline_results, optimized_results)
    write_comparison_markdown(summary)
    print("\nSaved results_baseline.json, results_optimized.json, and eval/comparison.md")
    print(
        f"Input token reduction: {summary['token_reduction_pct']}% | "
        f"Cost reduction: {summary['cost_reduction_pct']}%"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Daily Brew Baseline vs BM25 Optimized.")
    parser.add_argument(
        "--summarize",
        action="store_true",
        help="Recompute eval/comparison.md from existing results without making API calls.",
    )
    args = parser.parse_args()

    if args.summarize:
        summary = build_comparison_summary()
        write_comparison_markdown(summary)
        print("Updated eval/comparison.md (status:", summary["status"] + ")")
    else:
        run_evaluation()


if __name__ == "__main__":
    main()
