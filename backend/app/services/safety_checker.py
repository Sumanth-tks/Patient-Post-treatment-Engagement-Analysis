"""
Safety checker for LLM-generated clinical content.
Verifies that the LLM output does not introduce values
(numbers, drug names) that were not in the original source.
"""
import re
import logging

logger = logging.getLogger(__name__)

COMMON_DRUGS = {
    "metformin", "aspirin", "atorvastatin", "amlodipine", "paracetamol",
    "ibuprofen", "omeprazole", "pantoprazole", "losartan", "ramipril",
    "enalapril", "lisinopril", "insulin", "glibenclamide", "glimepiride",
    "azithromycin", "amoxicillin", "ciprofloxacin", "cefixime", "doxycycline",
    "prednisolone", "dexamethasone", "hydrocortisone", "warfarin",
    "clopidogrel", "atenolol", "propranolol", "furosemide", "spironolactone",
}


def _extract_numbers(text: str) -> set[str]:
    return set(re.findall(r"\b\d+(?:\.\d+)?\b", text or ""))


def _extract_drugs(text: str) -> set[str]:
    if not text:
        return set()
    words = re.findall(r"\b[a-zA-Z]+\b", text.lower())
    return {w for w in words if w in COMMON_DRUGS}


def check(source_payload: dict, llm_output: str) -> tuple[bool, str]:
    """
    Returns (passed: bool, reason: str).
    passed=True means the output is safe to send.
    """
    source_text = " ".join(str(v) for v in _flatten(source_payload))

    source_numbers = _extract_numbers(source_text)
    output_numbers = _extract_numbers(llm_output)
    hallucinated_numbers = output_numbers - source_numbers

    if hallucinated_numbers:
        reason = f"LLM introduced numbers not in source: {hallucinated_numbers}"
        logger.warning("Safety check FAILED — %s", reason)
        return False, reason

    source_drugs = _extract_drugs(source_text)
    output_drugs = _extract_drugs(llm_output)
    new_drugs = output_drugs - source_drugs

    if new_drugs:
        reason = f"LLM introduced drug names not in source: {new_drugs}"
        logger.warning("Safety check FAILED — %s", reason)
        return False, reason

    return True, "ok"


def _flatten(obj, depth: int = 0) -> list:
    """Recursively extract all string/number values from a dict/list."""
    if depth > 5:
        return []
    results = []
    if isinstance(obj, dict):
        for v in obj.values():
            results.extend(_flatten(v, depth + 1))
    elif isinstance(obj, list):
        for item in obj:
            results.extend(_flatten(item, depth + 1))
    elif obj is not None:
        results.append(str(obj))
    return results
