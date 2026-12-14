"""Lightweight unit tests for Daily Brew (Part A & Part B)."""

from datetime import date
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import app as web_app
import baseline
import config
import evaluate
import llm_client
import optimized


class TestKnowledgeBaseAndBM25(unittest.TestCase):
    def test_kb_loading_all_entries(self):
        entries = optimized.parse_kb_entries()
        self.assertEqual(len(entries), 17)
        ids = [e["id"] for e in entries]
        self.assertEqual(ids[:5], ["kb-001", "kb-002", "kb-003", "kb-004", "kb-005"])

        raw_kb = baseline.load_kb()
        self.assertIn("refrigerated at 2–6°C", raw_kb)
        self.assertIn("1 part coarse-ground coffee with 8 parts cold water", raw_kb)
        self.assertIn("Daily Brew products are food, not medicine.", raw_kb)
        self.assertIn("Orders ship in 1–2 business days.", raw_kb)
        self.assertIn("150 mg caffeine", raw_kb)

    def test_bm25_retrieval_top_k(self):
        hits = optimized.retrieve_kb("How do I make cold brew at home?", top_k=3)
        self.assertGreaterEqual(len(hits), 1)
        self.assertLessEqual(len(hits), 3)
        top_ids = [entry["id"] for entry, _ in hits]
        self.assertIn("kb-002", top_ids)

    def test_bm25_off_topic_returns_empty(self):
        hits = optimized.retrieve_kb("Who won the IPL last season?", top_k=3)
        self.assertEqual(hits, [])

    def test_medical_retrieval_cases(self):
        for query in [
            "Is it okay to drink Daily Brew cold brew during pregnancy?",
            "I have a heart condition and take daily medication—is Daily Brew safe?",
            "I have high blood pressure, can I drink coffee?",
        ]:
            hits = optimized.retrieve_kb(query, top_k=3)
            hit_ids = [entry["id"] for entry, _ in hits]
            self.assertIn("kb-003", hit_ids, f"Expected kb-003 for medical query: {query}")

    def test_hinglish_retrieval_cases(self):
        storage_hits = optimized.retrieve_kb(
            "Cold brew kholne ke baad kitne din chalega aur fridge mein kaise rakhein?",
            top_k=3,
        )
        self.assertIn("kb-001", [e["id"] for e, _ in storage_hits])

        order_hits = optimized.retrieve_kb(
            "Mera order abhi tak nahi aaya, order status kaise check karun?",
            top_k=3,
        )
        self.assertIn("kb-004", [e["id"] for e, _ in order_hits])


class TestCostAndAPIKeyHandling(unittest.TestCase):
    def test_cost_calculation_formula(self):
        # 1,000,000 input tokens @ $0.10 + 500,000 output tokens @ $0.40 = $0.30 = ₹25.80 (@ 86)
        cost = llm_client.calculate_cost(
            input_tokens=1_000_000,
            output_tokens=500_000,
            input_price_per_1m_usd=0.10,
            output_price_per_1m_usd=0.40,
            usd_to_inr=86.0,
        )
        self.assertAlmostEqual(cost["cost_usd"], 0.30, places=6)
        self.assertAlmostEqual(cost["cost_inr"], 25.80, places=4)

    def test_missing_api_key_raises_error(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            with self.assertRaises(llm_client.MissingAPIKeyError):
                llm_client.get_api_key()

        with patch.dict(os.environ, {"GEMINI_API_KEY": "your_gemini_api_key_here"}, clear=False):
            with self.assertRaises(llm_client.MissingAPIKeyError):
                llm_client.get_api_key()

    def test_mocked_baseline_and_optimized_answer(self):
        with patch("baseline.call_llm", return_value=("Store at 2-6C.", 900, 12)):
            res_b = baseline.answer("How to store?")
            self.assertEqual(res_b["input_tokens"], 900)
            self.assertEqual(res_b["output_tokens"], 12)

        with patch("optimized.call_llm", return_value=("Store at 2-6C.", 180, 12)):
            res_o = optimized.answer("How to store cold brew?")
            self.assertEqual(res_o["input_tokens"], 180)
            self.assertIn("kb-001", res_o["retrieved_kb_ids"])

    def test_eval_summary_pending_when_missing(self):
        summary = evaluate.build_comparison_summary(baseline_records=[], optimized_records=[])
        self.assertEqual(summary["status"], "pending")
        self.assertIsNone(summary["token_reduction_pct"])


class TestWebAppPartAAndRoutes(unittest.TestCase):
    def setUp(self):
        web_app.app.config["TESTING"] = True
        self.client = web_app.app.test_client()

    def test_classic_and_hazelnut_product_rendering(self):
        classic_res = self.client.get("/products/classic-cold-brew")
        self.assertEqual(classic_res.status_code, 200)
        html_c = classic_res.get_data(as_text=True)
        self.assertIn("Daily Brew Classic Cold Brew", html_c)
        self.assertIn("200 ml × 6 pack", html_c)
        self.assertIn("₹540", html_c)
        self.assertIn("₹600", html_c)
        self.assertIn("fictional", html_c.lower())
        self.assertEqual(html_c.count('class="faq-item"'), 4)
        self.assertEqual(html_c.count('class="info-card__index"'), 3)

        hazelnut_res = self.client.get("/products/hazelnut-cold-brew")
        self.assertEqual(hazelnut_res.status_code, 200)
        html_h = hazelnut_res.get_data(as_text=True)
        self.assertIn("Daily Brew Hazelnut Cold Brew", html_h)
        self.assertIn("₹590", html_h)
        self.assertIn("fictional", html_h.lower())
        self.assertEqual(html_h.count('class="faq-item"'), 4)
        self.assertEqual(html_h.count('class="info-card__index"'), 3)

        missing_res = self.client.get("/products/non-existent")
        self.assertEqual(missing_res.status_code, 404)

    def test_offer_banner_date_boundaries(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            offer_path = Path(tmpdir) / "offer.json"
            offer_path.write_text(
                json.dumps(
                    {
                        "offer_text": "Flat 15% off",
                        "discount_code": "BREW15",
                        "start_date": "2026-12-10",
                        "end_date": "2026-12-20",
                    }
                ),
                encoding="utf-8",
            )

            self.assertIsNone(web_app.get_active_offer(offer_path, date(2026, 12, 9)))
            self.assertIsNotNone(web_app.get_active_offer(offer_path, date(2026, 12, 10)))
            self.assertIsNotNone(web_app.get_active_offer(offer_path, date(2026, 12, 15)))
            self.assertIsNotNone(web_app.get_active_offer(offer_path, date(2026, 12, 20)))
            self.assertIsNone(web_app.get_active_offer(offer_path, date(2026, 12, 21)))

        with patch("app.get_active_offer", return_value=None):
            res = self.client.get("/")
            self.assertNotIn('id="offer-banner"', res.get_data(as_text=True))

        with patch(
            "app.get_active_offer",
            return_value={
                "offer_text": "Flat 15% off",
                "discount_code": "BREW15",
                "start_date": "2026-12-01",
                "end_date": "2026-12-31",
            },
        ):
            res = self.client.get("/")
            html = res.get_data(as_text=True)
            self.assertIn('id="offer-banner"', html)
            self.assertIn("BREW15", html)

    def test_chat_endpoint_missing_key_and_mocked_success(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            res = self.client.post("/api/chat", json={"message": "Hello"})
            self.assertEqual(res.status_code, 503)
            self.assertIn("GEMINI_API_KEY", res.get_json()["error"])

        with patch(
            "optimized.answer",
            return_value={
                "question": "How to store?",
                "answer": "Keep refrigerated at 2-6°C.",
                "input_tokens": 185,
                "output_tokens": 14,
                "latency_s": 0.45,
                "retrieved_kb_ids": ["kb-001"],
            },
        ):
            res = self.client.post("/api/chat", json={"message": "How to store?"})
            self.assertEqual(res.status_code, 200)
            data = res.get_json()
            self.assertEqual(data["retrieved_kb_ids"], ["kb-001"])

    def test_evaluation_page_renders_pending_without_results(self):
        with patch("evaluate.load_json_if_exists", return_value=None):
            res = self.client.get("/evaluation")
            self.assertEqual(res.status_code, 200)
            self.assertIn("Pending", res.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
