"""optimized.py: BM25 retrieval version of Brew Buddy.

Selects only the top 2-3 most relevant knowledge base entries per query
instead of sending the full knowledge base on every request.
"""

import re
import time
from pathlib import Path
from typing import List, Tuple

from rank_bm25 import BM25Okapi

import config
from llm_client import call_gemini

STOP_WORDS = {
    "a", "an", "and", "any", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "have", "how", "i", "if", "in", "is", "it", "me", "my", "no",
    "not", "of", "on", "or", "our", "s", "so", "that", "the", "there", "this",
    "to", "was", "we", "were", "what", "when", "where", "which", "who", "will",
    "with", "would", "you", "your",
}

# Lightweight English + Hinglish synonym expansion to improve BM25 recall
# across mixed-language queries and medical safety phrasing.
SYNONYM_MAP = {
    # Hinglish time, storage & brewing
    "din": ["days"],
    "kitne": ["many", "days", "long"],
    "kitna": ["much", "caffeine", "price"],
    "chalega": ["last", "finish", "days", "shelf", "life"],
    "chalta": ["last", "finish", "days"],
    "kholne": ["opened", "opening"],
    "khulne": ["opened", "opening"],
    "rakhe": ["store", "refrigerated", "fridge"],
    "rakhein": ["store", "refrigerated", "fridge"],
    "rakhna": ["store", "refrigerated", "fridge"],
    "fridge": ["refrigerated", "fridge"],
    "banaye": ["make", "brew", "prepare"],
    "banate": ["make", "brew", "prepare"],
    "banana": ["make", "brew", "prepare"],
    "ghar": ["home"],
    # Hinglish orders & pricing
    "mera": ["order"],
    "meri": ["order"],
    "aaya": ["arrived", "delivery", "order"],
    "aayega": ["delivery", "ship", "order"],
    "kahan": ["status", "order"],
    "kab": ["delivery", "days", "ship"],
    "daam": ["price", "mrp"],
    "kimat": ["price", "mrp"],
    "chhut": ["offer", "discount", "code"],
    # Hinglish & English medical/safety triggers
    "dil": ["heart", "doctor", "medical"],
    "dawai": ["medication", "medicine", "doctor"],
    "dawa": ["medication", "medicine", "doctor"],
    "garbhavati": ["pregnancy", "doctor"],
    "pregnant": ["pregnancy", "doctor"],
    "pregnancy": ["pregnancy", "doctor", "medical"],
    "heart": ["heart", "conditions", "doctor", "medical"],
    "medication": ["medication", "doctor", "medical"],
    "medicine": ["medicine", "doctor", "medical"],
    "blood": ["heart", "doctor", "medical"],
    "pressure": ["heart", "doctor", "medical"],
    "bp": ["heart", "doctor", "medical"],
    "diabetes": ["doctor", "medical"],
    "doctor": ["doctor", "consult", "medical"],
    "health": ["health", "safety", "doctor"],
    "acidity": ["doctor", "medical"],
    # Order & angry customer triggers
    "package": ["order", "delivery", "orders"],
    "parcel": ["order", "delivery", "orders"],
    "arrived": ["order", "delivery", "status"],
    "delayed": ["order", "delivery", "status"],
    "late": ["order", "delivery", "status"],
    "track": ["order", "status"],
    "tracking": ["order", "status"],
    "check": ["status", "order"],
    # Product & offer triggers
    "flavour": ["flavour", "flavor", "hazelnut"],
    "flavor": ["flavour", "flavor", "hazelnut"],
    "discount": ["offer", "offers", "code", "promo"],
    "promo": ["offer", "offers", "code", "promo"],
    "coupon": ["offer", "offers", "code", "promo"],
    "cost": ["price", "mrp", "priced"],
}

SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the retrieved knowledge base entries below. If the answer is not in them, say you are not sure and offer to connect the customer to the support team.
Never give medical advice. For pregnancy, heart conditions, or medication questions, advise the customer to consult their doctor.
For order-status questions, ask for the order number and offer to hand over to the support team.
Handle both English and Hinglish questions naturally (reply in the customer's language style or clear English/Hinglish).
Politely decline off-topic questions unrelated to Daily Brew or coffee.
Never invent prices, policies, or facts not present in the retrieved entries.

RETRIEVED KNOWLEDGE BASE:
{kb}
"""


def parse_kb_entries(kb_dir: Path | None = None) -> List[dict]:
    """Load and parse all kb/*.txt files into structured entry dicts."""
    directory = Path(kb_dir) if kb_dir else config.KB_DIR
    entries = []
    for path in sorted(directory.glob("*")):
        if not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            continue
        id_match = re.search(r"-\s*id:\s*(\S+)", raw)
        topic_match = re.search(r"topic:\s*(\S+)", raw)
        text_match = re.search(r"text:\s*(.+)", raw, re.DOTALL)

        entry_id = id_match.group(1).strip() if id_match else path.stem
        topic = topic_match.group(1).strip() if topic_match else "general"
        text = " ".join(text_match.group(1).split()) if text_match else raw
        entries.append(
            {
                "id": entry_id,
                "topic": topic,
                "text": text,
                "raw": raw,
            }
        )
    return entries


def tokenize(text: str, expand_synonyms: bool = True) -> List[str]:
    """Tokenize text into normalized keywords with optional Hinglish/domain expansion."""
    raw_tokens = re.findall(r"[a-z0-9]+", text.lower())
    tokens: List[str] = []
    for tok in raw_tokens:
        if tok in STOP_WORDS:
            continue
        tokens.append(tok)
        if expand_synonyms and tok in SYNONYM_MAP:
            tokens.extend(SYNONYM_MAP[tok])
    return tokens


class KBRetriever:
    """BM25 retriever over Daily Brew knowledge base entries."""

    def __init__(self, entries: List[dict]):
        self.entries = entries
        self.corpus_tokens = [
            tokenize(f"{e['topic']} {e['text']}", expand_synonyms=False)
            for e in entries
        ]
        self.bm25 = BM25Okapi(self.corpus_tokens) if entries else None

    def retrieve(self, query: str, top_k: int = 3) -> List[Tuple[dict, float]]:
        """Return up to top_k (2-3) relevant KB entries with positive BM25 scores."""
        if not self.entries or self.bm25 is None:
            return []
        query_tokens = tokenize(query, expand_synonyms=True)
        if not query_tokens:
            return []

        scores = self.bm25.get_scores(query_tokens)
        ranked = sorted(
            zip(self.entries, scores),
            key=lambda item: float(item[1]),
            reverse=True,
        )
        return [(entry, round(float(score), 4)) for entry, score in ranked[:top_k] if score > 0]


_DEFAULT_RETRIEVER: KBRetriever | None = None


def get_retriever() -> KBRetriever:
    """Return cached BM25 retriever instance."""
    global _DEFAULT_RETRIEVER
    if _DEFAULT_RETRIEVER is None:
        _DEFAULT_RETRIEVER = KBRetriever(parse_kb_entries())
    return _DEFAULT_RETRIEVER


def retrieve_kb(query: str, top_k: int | None = None) -> List[Tuple[dict, float]]:
    """Retrieve top 2-3 KB entries for a customer query."""
    k = config.TOP_K_KB if top_k is None else top_k
    return get_retriever().retrieve(query, top_k=k)


def format_retrieved_kb(retrieved: List[Tuple[dict, float]]) -> str:
    """Format retrieved KB entries for inclusion in the system prompt."""
    if not retrieved:
        return "(No matching knowledge base entries found.)"
    return "\n".join(entry["raw"] for entry, _ in retrieved)


def call_llm(system: str, user: str) -> Tuple[str, int, int]:
    """Call Gemini API using the same configurable model as baseline."""
    return call_gemini(system, user)


def answer(question: str, top_k: int | None = None) -> dict:
    """Answer a question using BM25-retrieved KB entries and return metrics."""
    retrieved = retrieve_kb(question, top_k=top_k)
    kb_context = format_retrieved_kb(retrieved)
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb_context), question)
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
        "retrieved_kb_ids": [entry["id"] for entry, _ in retrieved],
    }
