"""
Translation service using Ollama.
Supports EN ↔ HI ↔ TE translations.
Includes a simple in-memory cache to avoid re-translating identical strings.
"""
import hashlib
import logging
from functools import lru_cache

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

LANG_NAMES = {"en": "English", "hi": "Hindi", "te": "Telugu"}

# Simple in-process cache: key → translated text
_cache: dict[str, str] = {}


def _cache_key(text: str, src: str, tgt: str) -> str:
    return hashlib.md5(f"{src}:{tgt}:{text}".encode()).hexdigest()


def translate(text: str, target_lang: str, source_lang: str = "en") -> str:
    """
    Translate text from source_lang to target_lang.
    Returns original text on failure (safe fallback).
    """
    if not text or not text.strip():
        return text
    if source_lang == target_lang:
        return text

    key = _cache_key(text, source_lang, target_lang)
    if key in _cache:
        return _cache[key]

    src_name = LANG_NAMES.get(source_lang, source_lang)
    tgt_name = LANG_NAMES.get(target_lang, target_lang)

    prompt = (
        f"Translate the following {src_name} text to {tgt_name}.\n"
        f"Return ONLY the translated text, nothing else. "
        f"Keep all numbers, drug names, and dates unchanged.\n\n"
        f"Text: {text}\n\n"
        f"Translation:"
    )

    try:
        resp = httpx.post(
            f"{settings.ollama_base_url}/api/generate",
            json={
                "model": settings.ollama_model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1, "num_predict": 300},
            },
            timeout=45.0,
        )
        resp.raise_for_status()
        result = resp.json().get("response", "").strip()
        if result:
            _cache[key] = result
            return result
    except Exception as e:
        logger.warning("Translation failed (%s→%s): %s", source_lang, target_lang, e)

    return text  # fallback: return original


def translate_discharge_instructions(
    instructions: str,
    warning_signs: str,
    target_lang: str,
) -> dict[str, str]:
    """Translate both instruction fields together (fewer LLM calls)."""
    if target_lang == "en":
        return {"instructions": instructions, "warning_signs": warning_signs}
    return {
        "instructions": translate(instructions, target_lang),
        "warning_signs": translate(warning_signs, target_lang) if warning_signs else "",
    }
