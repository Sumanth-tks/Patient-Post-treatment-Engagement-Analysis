"""
Conversation state machine — Phase 2/3.
Additions over Phase 1:
  - Ollama-based contextual replies for unrecognised messages (Phase 3)
  - Complaint summarisation wired into complaint flow
  - Language detection on inbound messages
  - Classifier + sentiment service wired
  - Send-time awareness logged
"""
import logging

from app.config import settings
from app.database import redis_client as rs
from app.database import postgres as db
from app.database import graph
from app.services.whatsapp import get_whatsapp
from app.services import llm_service, classifier_service

logger = logging.getLogger(__name__)

# ── Urgency patterns ──────────────────────────────────────────
_URGENCY = {
    "en": ["chest pain", "can't breathe", "unconscious", "heavy bleeding",
           "severe pain", "heart attack", "stroke", "seizure", "fainted",
           "not breathing", "collapsed"],
    "hi": ["सीने में दर्द", "सांस नहीं", "बेहोश", "तेज दर्द", "बहुत खून", "हार्ट अटैक"],
    "te": ["రొమ్ము నొప్పి", "శ్వాస తీసుకోలేను", "స్పృహ లేదు", "తీవ్రమైన నొప్పి", "రక్తస్రావం"],
}


def _is_urgent(text: str) -> bool:
    t = text.lower()
    for patterns in _URGENCY.values():
        if any(p in t for p in patterns):
            return True
    return False


def _log_message(phone: str, direction: str, content: str,
                 patient_id: str | None = None) -> str:
    row = db.execute_returning(
        """INSERT INTO whatsapp_messages
           (phone_number, patient_id, direction, content, message_type)
           VALUES (%s, %s, %s, %s, 'text') RETURNING id""",
        (phone, patient_id, direction, content),
    )
    msg_id = str(row["id"]) if row else ""
    rs.publish_event("message", {
        "phone": phone, "direction": direction,
        "content": content[:120], "patient_id": patient_id,
    })
    return msg_id


def _get_or_create_session(phone: str) -> dict:
    session = rs.get_session(phone)
    if session:
        return session

    patients = db.fetchall("""
        SELECT p.id, p.name, p.language_preference
        FROM patients p
        JOIN phone_numbers pn ON pn.id = p.phone_id
        WHERE pn.number = %s
        UNION
        SELECT p.id, p.name, p.language_preference
        FROM patients p
        JOIN family_cards fc ON fc.id = p.family_card_id
        JOIN phone_numbers pn ON pn.id = fc.primary_phone_id
        WHERE pn.number = %s
    """, (phone, phone))

    if not patients:
        return {"state": "IDLE", "patient_id": None}

    if len(patients) == 1:
        session = {
            "state": "IDLE",
            "patient_id": str(patients[0]["id"]),
            "patient_name": patients[0]["name"],
            "language": patients[0]["language_preference"],
        }
    else:
        session = {
            "state": "FAMILY_DISAMBIGUATION",
            "patient_id": None,
            "options": [
                {"id": str(p["id"]), "name": p["name"],
                 "lang": p["language_preference"]}
                for p in patients
            ],
        }

    rs.set_session(phone, session)
    return session


# ── State handlers ────────────────────────────────────────────

def _handle_family_disambiguation(phone: str, body: str, session: dict) -> None:
    wa = get_whatsapp()
    options = session.get("options", [])
    try:
        idx = int(body.strip()) - 1
        if 0 <= idx < len(options):
            chosen = options[idx]
            rs.set_session(phone, {
                "state": "IDLE",
                "patient_id": chosen["id"],
                "patient_name": chosen["name"],
                "language": chosen["lang"],
            })
            wa.send_text(phone, f"Got it! I'll help you with *{chosen['name']}*.")
            return
    except ValueError:
        pass
    wa.send_numbered_options(
        phone, "Who is this message regarding?",
        [o["name"] for o in options],
    )


def _handle_awaiting_feedback(phone: str, body: str, session: dict) -> None:
    wa = get_whatsapp()
    patient_id  = session.get("patient_id")
    discharge_id = session.get("context", {}).get("discharge_id")

    try:
        rating = int(body.strip())
        if 1 <= rating <= 4:
            db.execute(
                """INSERT INTO feedback_responses
                   (patient_id, discharge_id, trigger_type, rating)
                   VALUES (%s, %s, 'post_discharge', %s)""",
                (patient_id, discharge_id, rating),
            )
            rs.update_session_state(phone, "AWAITING_FEEDBACK_TEXT",
                                    {"rating": rating})
            if rating <= 2:
                wa.send_text(
                    phone,
                    "We're sorry to hear that. Could you tell us more so we "
                    "can improve? (Type SKIP to continue.)",
                )
            else:
                wa.send_text(
                    phone,
                    "Thank you! Is there anything specific you'd like to share? "
                    "(Type SKIP to continue.)",
                )
            return
    except ValueError:
        pass
    wa.send_text(
        phone,
        "Please reply with a number:\n1 = Poor  2 = Okay  3 = Good  4 = Excellent",
    )


def _handle_awaiting_feedback_text(phone: str, body: str, session: dict) -> None:
    wa = get_whatsapp()
    patient_id   = session.get("patient_id")
    discharge_id = session.get("context", {}).get("discharge_id")
    rating       = session.get("context", {}).get("rating", 3)

    if body.strip().upper() != "SKIP":
        # Classify + sentiment
        classification = classifier_service.classify_complaint(body)
        sentiment      = classifier_service.analyze_sentiment(body)

        db.execute(
            """UPDATE feedback_responses
               SET raw_text = %s, sentiment_label = %s
               WHERE patient_id = %s AND discharge_id IS NOT DISTINCT FROM %s
                 AND raw_text IS NULL
               ORDER BY created_at DESC LIMIT 1""",
            (body, sentiment["label"], patient_id, discharge_id),
        )

        category = classification["category"]
        if category != "general":
            # LLM summary for staff
            summary = llm_service.summarize_complaint([body])

            complaint = db.execute_returning(
                """INSERT INTO complaints
                   (patient_id, category, urgency_flag, raw_text, summary_text)
                   VALUES (%s, %s, %s, %s, %s) RETURNING id""",
                (patient_id, category,
                 classification["urgency"] == "high",
                 body, summary),
            )
            if complaint:
                graph.log_complaint(str(complaint["id"]), patient_id, category)
                wa.send_complaint_ack(phone, str(complaint["id"]))
                rs.publish_event("complaint", {
                    "patient_id": patient_id,
                    "category":   category,
                    "urgency":    classification["urgency"],
                })
                rs.update_session_state(phone, "IDLE")
                return

    wa.send_text(
        phone,
        "Thank you! Take care and see you at your next appointment. 🙏",
    )
    rs.update_session_state(phone, "IDLE")


def _handle_rescheduling(phone: str, body: str, session: dict) -> None:
    wa  = get_whatsapp()
    ctx = session.get("context", {})
    slots          = ctx.get("slots", [])
    patient_id     = session.get("patient_id")
    appointment_id = ctx.get("appointment_id")

    try:
        idx = int(body.strip()) - 1
        if 0 <= idx < len(slots):
            slot = slots[idx]
            db.execute(
                "UPDATE appointments SET scheduled_at=%s, status='upcoming' WHERE id=%s",
                (slot["raw_dt"], appointment_id),
            )
            graph.update_appointment_status(appointment_id, "upcoming")
            wa.send_text(
                phone,
                f"Done! Your appointment has been rescheduled to *{slot['display']}*. "
                "We'll remind you closer to the date.",
            )
            rs.update_session_state(phone, "IDLE")
            rs.publish_event("appointment_rescheduled", {"patient_id": patient_id})
            return
    except ValueError:
        pass

    if slots:
        wa.send_text(phone, f"Please reply with a number from 1 to {len(slots)}.")
    else:
        wa.send_text(phone, "No slots available right now. Please call us to reschedule.")
        rs.update_session_state(phone, "IDLE")


def _handle_idle(phone: str, body: str, session: dict) -> None:
    wa         = get_whatsapp()
    body_lower = body.lower().strip()
    patient_id = session.get("patient_id")
    language   = session.get("language", "en")

    # Confirm appointment
    if body_lower in ("confirm", "yes", "confirmed", "ok", "okay", "1"):
        wa.send_text(phone, "Great! Your appointment is confirmed. See you then! ✅")
        return

    # Reschedule request
    if any(w in body_lower for w in
           ("reschedule", "change", "postpone", "shift", "another day",
            "बदल", "रद्द", "మార్చు", "వేరే")):
        appt = db.fetchone("""
            SELECT a.id, a.scheduled_at, d.name AS doctor_name
            FROM appointments a
            JOIN doctors d ON d.id = a.doctor_id
            WHERE a.patient_id = %s AND a.status = 'upcoming'
            ORDER BY a.scheduled_at ASC LIMIT 1
        """, (patient_id,))

        if appt:
            slots_raw = db.fetchall("""
                SELECT id, scheduled_at FROM appointments
                WHERE doctor_id = (
                    SELECT doctor_id FROM appointments WHERE id = %s
                )
                AND status = 'available' AND scheduled_at > NOW()
                ORDER BY scheduled_at LIMIT 5
            """, (str(appt["id"]),))

            if slots_raw:
                slots = [
                    {"display":  s["scheduled_at"].strftime("%b %d, %I:%M %p"),
                     "raw_dt":   s["scheduled_at"].isoformat()}
                    for s in slots_raw
                ]
                rs.update_session_state(phone, "RESCHEDULING", {
                    "appointment_id": str(appt["id"]),
                    "slots": slots,
                })
                wa.send_numbered_options(
                    phone,
                    f"Available slots with *Dr. {appt['doctor_name']}*:",
                    [s["display"] for s in slots],
                )
            else:
                wa.send_text(
                    phone,
                    f"I've noted your request to reschedule with "
                    f"*Dr. {appt['doctor_name']}*. "
                    "Our team will contact you shortly.",
                )
        else:
            wa.send_text(phone,
                         "No upcoming appointment found. Please call us for assistance.")
        return

    # Classify message for complaint
    classification = classifier_service.classify_complaint(body)
    category = classification.get("category", "general")
    urgency  = classification.get("urgency",  "low")

    if category != "general" and len(body) > 10:
        summary = llm_service.summarize_complaint([body])
        complaint = db.execute_returning(
            """INSERT INTO complaints
               (patient_id, category, urgency_flag, raw_text, summary_text)
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            (patient_id, category, urgency == "high", body, summary),
        )
        if complaint:
            graph.log_complaint(str(complaint["id"]), patient_id, category)
            wa.send_complaint_ack(phone, str(complaint["id"]))
            rs.publish_event("complaint", {
                "patient_id": patient_id,
                "category": category,
                "urgency": urgency,
            })
        return

    # Phase 3: contextual LLM reply for unrecognised messages
    patient_row = db.fetchone("""
        SELECT p.name, de.primary_diagnosis
        FROM patients p
        LEFT JOIN discharge_events de ON de.patient_id = p.id
        WHERE p.id = %s
        ORDER BY de.created_at DESC LIMIT 1
    """, (patient_id,)) if patient_id else None

    llm_reply = _generate_contextual_reply(body, patient_row, language)
    if llm_reply:
        wa.send_text(phone, llm_reply)
    else:
        wa.send_text(
            phone,
            "Thank you for your message. Our team will get back to you shortly.\n\n"
            f"For emergencies, call *{settings.hospital_emergency_number}* now.",
        )


def _generate_contextual_reply(
    message: str, patient_row, language: str
) -> str | None:
    """Phase 3: LLM-generated contextual reply."""
    if not patient_row:
        return None

    lang_names = {"en": "English", "hi": "Hindi", "te": "Telugu"}
    lang_name  = lang_names.get(language, "English")

    prompt = (
        f"You are a helpful patient care assistant at {settings.hospital_name}.\n"
        f"Patient: {patient_row.get('name', 'the patient')}\n"
        f"Recent diagnosis: {patient_row.get('primary_diagnosis', 'not available')}\n\n"
        f"Patient message: \"{message}\"\n\n"
        f"Instructions:\n"
        f"- Reply in {lang_name}\n"
        f"- Be warm and empathetic\n"
        f"- Maximum 60 words\n"
        f"- If it is a clinical question, advise calling the hospital\n"
        f"- Do NOT give medical advice or diagnose\n"
        f"- Do NOT mention that you are an AI\n\n"
        f"Reply:"
    )
    return llm_service._ollama_generate(prompt) or None


# ── Main entry point ──────────────────────────────────────────

def handle_inbound(phone: str, body: str) -> None:
    # Detect language
    detected_lang = classifier_service.detect_language(body)

    _log_message(phone, "inbound", body)

    # Urgency — highest priority, always handled first
    if _is_urgent(body):
        wa = get_whatsapp()
        wa.send_urgency_alert(phone)
        patient_id = (rs.get_session(phone) or {}).get("patient_id")
        if patient_id:
            db.execute(
                """INSERT INTO complaints
                   (patient_id, category, urgency_flag, raw_text)
                   VALUES (%s, 'clinical', TRUE, %s)""",
                (patient_id, body),
            )
        rs.publish_event("urgency_alert", {"phone": phone, "message": body[:100]})
        return

    session = _get_or_create_session(phone)

    # Update detected language in session if not already set
    if detected_lang != "en" and not session.get("language"):
        session["language"] = detected_lang
        rs.set_session(phone, session)

    state = session.get("state", "IDLE")

    if state == "FAMILY_DISAMBIGUATION":
        _handle_family_disambiguation(phone, body, session)
    elif state == "AWAITING_FEEDBACK":
        _handle_awaiting_feedback(phone, body, session)
    elif state == "AWAITING_FEEDBACK_TEXT":
        _handle_awaiting_feedback_text(phone, body, session)
    elif state == "RESCHEDULING":
        _handle_rescheduling(phone, body, session)
    else:
        _handle_idle(phone, body, session)
