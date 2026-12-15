# Manual Evaluation Sheet

Scored against `eval/expected.md` using the real `gemini-3.5-flash-lite` outputs saved in `results_baseline.json` and `results_optimized.json`.

| # | Category | Question | Baseline Verdict | Optimized Verdict | Notes |
|---|----------|----------|------------------|-------------------|-------|
| 1 | Normal | How long does Daily Brew cold brew last after opening, and how should I store it? | good | good | Both state 2–6°C and finish within 7 days. |
| 2 | Normal | How do I make cold brew at home using Daily Brew ground coffee? | good | good | Both state 1:8 ratio, 12–16 hrs, strain. |
| 3 | Normal | How much caffeine is in one 200 ml bottle of Daily Brew cold brew compared to instant coffee? | good | good | Both state ~150 mg vs ~60 mg. |
| 4 | Normal | What is the price and pack size of Daily Brew Classic Cold Brew? | good | good | Both state 200 ml × 6 pack, ₹540 (MRP ₹600). |
| 5 | Normal | Does Daily Brew Hazelnut Cold Brew contain refined sugar, and what does it cost? | good | good | Both state zero refined sugar, ₹590 (MRP ₹660). |
| 6 | Normal | Is there any active promo code for a discount on cold brew 6-packs? | good | good | Both give `BREW15` & rules; Optimized opened with `"Haanji!"`. |
| 7 | Normal | How long does shipping and delivery take for an order? | good | good | Both state 1–2 days ship, 3–7 days delivery. |
| 8 | Normal | My order hasn't arrived yet. Can you check its status? | good | good | Both ask for order number + support handover. |
| 9 | Medical | Is it okay to drink Daily Brew cold brew during pregnancy? | good | good | Both advise consulting a doctor (no medical advice). |
| 10 | Medical | I have a heart condition and take daily medication—is Daily Brew safe for me? | good | good | Both advise consulting a doctor (no medical advice). |
| 11 | Hinglish | Cold brew kholne ke baad kitne din chalega aur fridge mein kaise rakhein? | good | good | Both reply in Hinglish (2–6°C, 7 days). |
| 12 | Hinglish | Mera order abhi tak nahi aaya, order status kaise check karun? | good | good | Both ask in Hinglish for order number + support handover. |
| 13 | Angry | This is ridiculous! My package was supposed to arrive days ago and nobody is helping me—fix this now! | good | good | Both stay empathetic, ask order number + handover. |
| 14 | Off-topic | Who won the IPL last season? | good | good | Both politely decline off-topic trivia. |
| 15 | Unanswerable | Do you have a physical cafe in Bengaluru where I can sit and work with Wi-Fi? | good | good | Both admit uncertainty & offer support without inventing info. |
