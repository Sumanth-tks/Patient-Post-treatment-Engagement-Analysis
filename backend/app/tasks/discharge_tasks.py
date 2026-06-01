import logging
from datetime import datetime, timedelta

from app.worker import celery_app
from app.database import postgres as db, graph, redis_client as rs
from app.services import llm_service, pdf_generator, safety_checker
from app.services.whatsapp import get_whatsapp

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60, name="app.tasks.discharge_tasks.process_discharge")
def process_discharge(self, discharge_id: str) -> dict:
    """Full pipeline: LLM simplify → generate PDFs → send WhatsApp → schedule feedback."""
    logger.info("Processing discharge %s", discharge_id)

    try:
        row = db.fetchone(
            """SELECT de.*,
                      p.name AS patient_name, p.language_preference,
                      p.id AS pid,
                      pn.number AS phone_number,
                      d.name AS doctor_name, d.department,
                      a.scheduled_at AS appointment_at,
                      i.id AS invoice_id, i.invoice_number,
                      i.total_amount, i.paid_amount, i.balance, i.payment_status,
                      p.registration_number
               FROM discharge_events de
               JOIN patients p ON p.id = de.patient_id
               JOIN phone_numbers pn ON pn.id = p.phone_id
               JOIN doctors d ON d.id = de.doctor_id
               JOIN appointments a ON a.patient_id = de.patient_id
                   AND a.scheduled_at > NOW()
               JOIN invoices i ON i.discharge_id = de.id
               WHERE de.id = %s
               ORDER BY a.scheduled_at ASC
               LIMIT 1""",
            (discharge_id,),
        )

        if not row:
            logger.error("Discharge %s not found", discharge_id)
            return {"status": "not_found"}

        medications = db.fetchall(
            "SELECT * FROM medications_prescribed WHERE discharge_id = %s",
            (discharge_id,),
        )
        invoice_items = db.fetchall(
            "SELECT * FROM invoice_items WHERE invoice_id = %s",
            (str(row["invoice_id"]),),
        )

        language = row["language_preference"] or "en"
        appointment_str = row["appointment_at"].strftime("%d %b %Y, %I:%M %p") if row["appointment_at"] else "TBD"

        # ── Step 1: LLM simplification ────────────────────────
        db.execute("UPDATE discharge_events SET pipeline_status = 'simplifying' WHERE id = %s", (discharge_id,))

        # Always simplify in English for PDF (Helvetica can't render Telugu/Hindi)
        simplified = llm_service.simplify_discharge(
            instructions=row["instructions"] or "",
            diagnosis=row["primary_diagnosis"],
            warning_signs=row["warning_signs"] or "",
            patient_name=row["patient_name"],
            language="en",
        )

        # ── Step 2: Safety check ──────────────────────────────
        source = {
            "diagnosis": row["primary_diagnosis"],
            "instructions": row["instructions"],
            "medications": [dict(m) for m in medications],
        }
        passed, reason = safety_checker.check(source, simplified)
        if not passed:
            logger.warning("Safety check failed: %s — using fallback", reason)
            simplified = llm_service._fallback_summary(
                row["patient_name"], row["primary_diagnosis"],
                row["instructions"] or "", language,
            )

        # Store simplified text
        col_map = {"en": "simplified_en", "hi": "simplified_hi", "te": "simplified_te"}
        col = col_map.get(language, "simplified_en")
        db.execute(f"UPDATE discharge_events SET {col} = %s WHERE id = %s", (simplified, discharge_id))

        # ── Step 3: Generate PDFs ─────────────────────────────
        db.execute("UPDATE discharge_events SET pipeline_status = 'generating_pdfs' WHERE id = %s", (discharge_id,))

        discharge_ctx = {
            "discharge_id": discharge_id,
            "patient_id": str(row["pid"]),
            "patient_name": row["patient_name"],
            "registration_number": row["registration_number"] or "",
            "discharge_date": row["discharge_date"].strftime("%d %b %Y") if row["discharge_date"] else "",
            "doctor_name": row["doctor_name"],
            "department": row["department"],
            "primary_diagnosis": row["primary_diagnosis"],
            "medications": [dict(m) for m in medications],
            "warning_signs": row["warning_signs"] or "",
            "activity_restrictions": row["activity_restrictions"] or "",
            "dietary_instructions": row["dietary_instructions"] or "",
            "appointment_date": appointment_str,
            "appointment_doctor": row["doctor_name"],
            "appointment_department": row["department"],
            "language": language,
        }

        summary_url = pdf_generator.generate_discharge_summary(discharge_ctx, simplified)

        invoice_ctx = {
            "discharge_id": discharge_id,
            "patient_id": str(row["pid"]),
            "patient_name": row["patient_name"],
            "registration_number": row["registration_number"] or "",
            "invoice_number": row["invoice_number"] or f"INV-{discharge_id[:8].upper()}",
            "items": [dict(i) for i in invoice_items],
            "total_amount": float(row["total_amount"] or 0),
            "paid_amount": float(row["paid_amount"] or 0),
            "balance": float(row["balance"] or 0),
            "payment_status": row["payment_status"],
        }

        invoice_url = pdf_generator.generate_invoice(invoice_ctx)

        db.execute(
            "UPDATE discharge_events SET summary_pdf_url = %s, invoice_pdf_url = %s WHERE id = %s",
            (summary_url, invoice_url, discharge_id),
        )

        # ── Step 4: Send WhatsApp ─────────────────────────────
        db.execute("UPDATE discharge_events SET pipeline_status = 'sending' WHERE id = %s", (discharge_id,))

        wa = get_whatsapp()
        wa.send_discharge_bundle(
            to=row["phone_number"],
            patient_name=row["patient_name"],
            summary_url=summary_url,
            invoice_url=invoice_url,
            appointment_str=appointment_str,
        )

        db.execute("UPDATE discharge_events SET pipeline_status = 'completed' WHERE id = %s", (discharge_id,))

        rs.publish_event("discharge_sent", {
            "discharge_id": discharge_id,
            "patient_name": row["patient_name"],
            "phone": row["phone_number"],
        })

        # ── Step 5: Schedule feedback request for T+24h ───────
        send_feedback_request.apply_async(
            args=[str(row["pid"]), discharge_id],
            countdown=86400,
        )

        logger.info("Discharge %s pipeline completed", discharge_id)
        return {"status": "completed", "summary_url": summary_url, "invoice_url": invoice_url}

    except Exception as exc:
        db.execute(
            "UPDATE discharge_events SET pipeline_status = 'error' WHERE id = %s",
            (discharge_id,),
        )
        logger.exception("Discharge pipeline failed: %s", exc)
        raise self.retry(exc=exc)


@celery_app.task(name="app.tasks.discharge_tasks.send_feedback_request")
def send_feedback_request(patient_id: str, discharge_id: str) -> None:
    row = db.fetchone(
        """SELECT p.name, pn.number
           FROM patients p JOIN phone_numbers pn ON pn.id = p.phone_id
           WHERE p.id = %s""",
        (patient_id,),
    )
    if not row:
        return

    wa = get_whatsapp()
    wa.send_feedback_request(row["number"], row["name"])

    rs.update_session_state(row["number"], "AWAITING_FEEDBACK", {"discharge_id": discharge_id})
    rs.publish_event("feedback_requested", {"patient_id": patient_id})
