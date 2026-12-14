# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
import glob
import json
import time
from pathlib import Path

from llm_client import call_gemini

BASE_DIR = Path(__file__).resolve().parent


def load_kb():
    text = ""
    for path in sorted(glob.glob(str(BASE_DIR / "kb" / "*"))):
        with open(path, encoding="utf-8") as f:
            text += f.read() + "\n"
    return text


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you are not sure and offer to connect the customer to the support team.
Never give medical advice. For pregnancy, heart conditions, or medication questions, advise the customer to consult their doctor.
For order-status questions, ask for the order number and offer to hand over to the support team.
Handle both English and Hinglish questions naturally (reply in the customer's language style or clear English/Hinglish).
Politely decline off-topic questions unrelated to Daily Brew or coffee.
Never invent prices, policies, or facts not present in the knowledge base.

KNOWLEDGE BASE:
{kb}
"""


def call_llm(system, user):
    """Call Gemini API and return (answer_text, input_tokens, output_tokens)."""
    return call_gemini(system, user)


def answer(question):
    kb = load_kb()
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
    }


if __name__ == "__main__":
    with open(BASE_DIR / "eval" / "questions.txt", encoding="utf-8") as f:
        questions = [q.strip() for q in f if q.strip()]
    results = [answer(q) for q in questions]
    with open(BASE_DIR / "results_baseline.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
