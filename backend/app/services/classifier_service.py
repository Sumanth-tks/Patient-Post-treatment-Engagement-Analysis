"""
Classifier & sentiment service using Ollama (zero-shot).
Provides: complaint classification, sentiment analysis, language detection.
Falls back to keyword rules when Ollama is unavailable.
"""
import json
import logging
import re

import httpx
from langdetect import detect, LangDetectException

from app.config import settings

logger = logging.getLogger(__name__)

COMPLAINT_CATEGORIES = ["billing", "staff", "clinical", "facility", "general"]

# Keyword fallbacks (deterministic, Ollama-independent)
_CATEGORY_KEYWORDS = {
    "billing":  ["bill", "charge", "payment", "invoice", "fee", "money", "price", "cost",
                 "बिल", "पैसे", "రుసుము", "బిల్"],
    "staff":    ["nurse", "doctor", "rude", "staff", "behavior", "attitude", "responsive",
                 "नर्स", "स्टाफ", "నర్సు", "సిబ్బంది"],
    "facility": ["clean", "dirty", "toilet", "food", "room", "parking", "waiting", "queue",
                 "साफ", "खाना", "గది", "శుభ్రత", "వేచి"],
    "clinical": ["medicine", "wrong", "treatment", "diagnosis", "dosage", "prescription",
                 "दवा", "इलाज", "మందు", "చికిత్స"],
}


def _call_ollama(prompt: str, max_tokens: int = 120) -> str | None:
    try:
        resp = httpx.post(
            f"{settings.ollama_base_url}/api/generate",
            json={
                "model": settings.ollama_model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1, "num_predict": max_tokens},
            },
            timeout=30.0,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
    except Exception as e:
        logger.debug("Ollama unavailable: %s", e)
        return None


def _extract_json(text: str) -> dict:
    """Extract first JSON object from LLM output."""
    try:
        match = re.search(r"\{[^}]+\}", text, re.DOTALL)
        if match:
            return json.loads(match.group())
    except Exception:
        pass
    return {}


# ── Complaint classification ──────────────────────────────────

def classify_complaint(text: str) -> dict:
    """
    Returns: {"category": str, "urgency": str, "confidence": float}
    """
    prompt = (
        "Classify this patient message. Respond ONLY with JSON.\n\n"
        f'Message: "{text}"\n\n'
        'Categories: billing, staff, clinical, facility, general\n'
        'Urgency: low, medium, high\n\n'
        'JSON: {"category": "...", "urgency": "...", "confidence": 0.0}'
    )

    raw = _call_ollama(prompt)
    if raw:
        parsed = _extract_json(raw)
        category = parsed.get("category", "").lower()
        urgency  = parsed.get("urgency",  "low").lower()
        conf     = float(parsed.get("confidence", 0.7))

        if category in COMPLAINT_CATEGORIES:
            return {"category": category, "urgency": urgency, "confidence": conf}

    # Keyword fallback
    text_lower = text.lower()
    for cat, keywords in _CATEGORY_KEYWORDS.items():
        if any(k in text_lower for k in keywords):
            return {"category": cat, "urgency": "low", "confidence": 0.6}

    return {"category": "general", "urgency": "low", "confidence": 0.5}


# ── Sentiment analysis ────────────────────────────────────────

def analyze_sentiment(text: str) -> dict:
    """
    Returns: {"label": "positive"|"neutral"|"negative", "score": float}
    score: 0.0 = very negative, 1.0 = very positive.
    """
    prompt = (
        "Analyze the sentiment of this patient feedback.\n"
        "Respond ONLY with JSON.\n\n"
        f'Text: "{text}"\n\n'
        'JSON: {"label": "positive", "score": 0.85}'
    )

    raw = _call_ollama(prompt, max_tokens=60)
    if raw:
        parsed = _extract_json(raw)
        label = parsed.get("label", "").lower()
        score = float(parsed.get("score", 0.5))
        if label in ("positive", "neutral", "negative"):
            return {"label": label, "score": round(score, 3)}

    # Keyword fallback
    text_lower = text.lower()
    positive_kw = ["good", "great", "excellent", "thank", "happy", "satisfied",
                   "अच्छा", "धन्यवाद", "superb", "wonderful", "మంచి", "సంతోషం"]
    negative_kw = ["bad", "poor", "rude", "wrong", "long wait", "not good",
                   "खराब", "बुरा", "చెడు", "నిరాశ", "complaint"]
    pos = sum(1 for k in positive_kw if k in text_lower)
    neg = sum(1 for k in negative_kw if k in text_lower)

    if pos > neg:
        return {"label": "positive", "score": 0.75}
    if neg > pos:
        return {"label": "negative", "score": 0.25}
    return {"label": "neutral", "score": 0.50}


# ── Language detection ────────────────────────────────────────

def detect_language(text: str) -> str:
    """
    Returns ISO 639-1 code mapped to our supported set: en | hi | te
    Defaults to 'en' on failure.
    """
    try:
        lang = detect(text)
        if lang == "te":
            return "te"
        if lang in ("hi", "ur"):
            return "hi"
        return "en"
    except LangDetectException:
        return "en"


# ── Optimal send-hour ─────────────────────────────────────────

def get_best_send_hour(patient_id: str) -> int:
    """
    Return the hour (0-23) when this patient is most responsive
    based on historical inbound message timestamps.
    Defaults to 10 AM if no data.
    """
    from app.database.postgres import fetchone
    row = fetchone("""
        SELECT EXTRACT(HOUR FROM sent_at)::int AS hour
        FROM whatsapp_messages
        WHERE patient_id = %s AND direction = 'inbound'
        GROUP BY hour
        ORDER BY COUNT(*) DESC
        LIMIT 1
    """, (patient_id,))
    return row["hour"] if row else 10
