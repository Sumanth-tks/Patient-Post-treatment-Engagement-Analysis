import logging
import httpx
from app.config import settings

logger = logging.getLogger(__name__)

LANG_INSTRUCTION = {
    "en": "Write in simple English at a Grade 6 reading level.",
    "hi": "सरल हिंदी में लिखें। (Write in simple Hindi.)",
    "te": "సాధారణ తెలుగులో రాయండి. (Write in simple Telugu.)",
    "ur": "آسان اردو میں لکھیں۔ (Write in simple Urdu.)",
}


def _ollama_generate(prompt: str, system: str = "") -> str:
    """Call Ollama's /api/generate endpoint. Returns empty string on failure."""
    try:
        payload: dict = {
            "model": settings.ollama_model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.3, "num_predict": 400},
        }
        if system:
            payload["system"] = system

        resp = httpx.post(
            f"{settings.ollama_base_url}/api/generate",
            json=payload,
            timeout=60.0,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
    except Exception as e:
        logger.warning("Ollama unavailable: %s", e)
        return ""


def simplify_discharge(
    instructions: str,
    diagnosis: str,
    warning_signs: str,
    patient_name: str,
    language: str = "en",
) -> str:
    lang_note = LANG_INSTRUCTION.get(language, LANG_INSTRUCTION["en"])

    prompt = f"""You are a patient communication specialist at a hospital.
Convert the following clinical discharge information into simple, warm language
that a patient can easily understand.

{lang_note}

Rules:
- No medical jargon.
- Short sentences (max 15 words each).
- Keep ALL medication names, doses, and dates exactly as written.
- Address the patient as "{patient_name}".
- Maximum 150 words total.
- Do not add any information not present in the source text.

Diagnosis: {diagnosis}
Instructions: {instructions}
Warning signs: {warning_signs or 'None specified'}

Write the simplified patient message now:"""

    result = _ollama_generate(prompt)
    if not result:
        return _fallback_summary(patient_name, diagnosis, instructions, language)
    return result


def generate_reschedule_message(
    patient_name: str,
    doctor_name: str,
    missed_date: str,
    language: str = "en",
) -> str:
    lang_note = LANG_INSTRUCTION.get(language, LANG_INSTRUCTION["en"])
    prompt = f"""Write a warm, empathetic WhatsApp message to {patient_name}
who missed their appointment with Dr. {doctor_name} on {missed_date}.
{lang_note}
Keep it under 60 words. Do not list slots (they will be added separately).
Sound caring, not scolding."""

    result = _ollama_generate(prompt)
    if not result:
        first = patient_name.split()[0]
        return (
            f"Hi {first}, we noticed you missed your appointment with "
            f"Dr. {doctor_name} on {missed_date}. We hope you are doing well!"
        )
    return result


def summarize_complaint(messages: list[str]) -> str:
    if not messages:
        return "No messages provided."
    conversation = "\n".join(f"Patient: {m}" for m in messages)
    prompt = f"""Summarize this patient complaint for hospital staff review.
Format your response as:
Category: [billing/clinical/staff/facility/other]
Urgency: [low/medium/high]
Summary: [2 sentences maximum]

Conversation:
{conversation}"""

    result = _ollama_generate(prompt, system="You are a hospital complaint management assistant.")
    return result or f"Patient complaint recorded. Original: {messages[-1][:200]}"


# ── Fallback templates (when Ollama is unavailable) ───────────

def _fallback_summary(
    patient_name: str, diagnosis: str, instructions: str, language: str
) -> str:
    templates = {
        "en": (
            f"Dear {patient_name},\n\n"
            f"You have been discharged. Diagnosis: {diagnosis}.\n\n"
            f"Instructions: {instructions}\n\n"
            f"Please follow your doctor's advice and attend your follow-up appointment."
        ),
        "hi": (
            f"प्रिय {patient_name},\n\n"
            f"आपको अस्पताल से छुट्टी दी गई है। निदान: {diagnosis}।\n\n"
            f"कृपया डॉक्टर की सलाह का पालन करें।"
        ),
        "te": (
            f"ప్రియమైన {patient_name},\n\n"
            f"మీరు ఆసుపత్రి నుండి విడుదల చేయబడ్డారు. రోగనిర్ధారణ: {diagnosis}.\n\n"
            f"దయచేసి డాక్టర్ సలహాను అనుసరించండి."
        ),
        "ur": (
            f"عزیز {patient_name}،\n\n"
            f"آپ کو ہسپتال سے فارغ کر دیا گیا ہے۔ تشخیص: {diagnosis}۔\n\n"
            f"براہ کرم ڈاکٹر کی ہدایات پر عمل کریں۔"
        ),
    }
    return templates.get(language, templates["en"])
