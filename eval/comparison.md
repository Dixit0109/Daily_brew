# Evaluation Comparison

Evaluated with `gemini-3.5-flash-lite`.

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---|---:|---:|---:|---:|---:|
| Baseline | 1278.9 | 41.6 | ₹41.94 | 6.79 | 15/15 |
| Optimized (BM25) | 349.9 | 48.5 | ₹19.45 | 4.88 | 15/15 |

- **Input token reduction:** 72.6%
- **Estimated API cost reduction:** 53.6%
- **Pricing config:** $0.3/1M input, $2.5/1M output, USD/INR = 86.0 ([Gemini API Pricing](https://ai.google.dev/gemini-api/docs/pricing))
