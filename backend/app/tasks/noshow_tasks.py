import logging
from datetime import datetime, timedelta, timezone

from app.worker import celery_app
from app.database import postgres as db, redis_client as rs, graph
from app.services.whatsapp import get_whatsapp
from app.ml.noshow_predictor import predict

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.noshow_tasks.detect_noshows")
def detect_noshows() -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=2)

    missed = db.fetchall(
        """SELECT a.id, a.patient_id, a.scheduled_at,
                  p.name AS patient_name, p.language_preference,
                  pn.number AS phone_number,
                  d.name AS doctor_name, d.id AS doctor_id
           FROM appointments a
           JOIN patients p ON p.id = a.patient_id
           JOIN phone_numbers pn ON pn.id = p.phone_id
           JOIN doctors d ON d.id = a.doctor_id
           WHERE a.status = 'upcoming'
             AND a.scheduled_at < %s""",
        (cutoff,),
    )

    handled = 0
    for appt in missed:
        try:
            db.execute(
                "UPDATE appointments SET status = 'no_show' WHERE id = %s",
                (str(appt["id"]),),
            )
            graph.update_appointment_status(str(appt["id"]), "no_show")
            graph.log_reminder_outcome(str(appt["patient_id"]), str(appt["id"]), "no_show")

            rs.publish_event("no_show_detected", {
                "patient_name": appt["patient_name"],
                "doctor_name": appt["doctor_name"],
            })

            handle_noshow.delay(str(appt["id"]))
            handled += 1
        except Exception as e:
            logger.error("No-show handling failed for %s: %s", appt["id"], e)

    return {"handled": handled}


@celery_app.task(name="app.tasks.noshow_tasks.handle_noshow")
def handle_noshow(appointment_id: str) -> None:
    appt = db.fetchone(
        """SELECT a.*, p.name AS patient_name, p.language_preference,
                  pn.number AS phone_number,
                  d.name AS doctor_name, d.id AS doctor_id
           FROM appointments a
           JOIN patients p ON p.id = a.patient_id
           JOIN phone_numbers pn ON pn.id = p.phone_id
           JOIN doctors d ON d.id = a.doctor_id
           WHERE a.id = %s""",
        (appointment_id,),
    )
    if not appt:
        return

    # Get available slots for the same doctor
    slots_raw = db.fetchall(
        """SELECT id, scheduled_at FROM appointments
           WHERE doctor_id = %s AND status = 'available' AND scheduled_at > NOW()
           ORDER BY scheduled_at LIMIT 5""",
        (str(appt["doctor_id"]),),
    )

    wa = get_whatsapp()
    missed_date = appt["scheduled_at"].strftime("%d %b %Y") if appt["scheduled_at"] else "your last appointment"

    if slots_raw:
        slot_displays = [s["scheduled_at"].strftime("%b %d, %I:%M %p") for s in slots_raw]
        wa.send_reschedule_offer(
            to=appt["phone_number"],
            patient_name=appt["patient_name"],
            doctor_name=appt["doctor_name"],
            missed_date=missed_date,
            slots=slot_displays,
        )
        rs.update_session_state(appt["phone_number"], "RESCHEDULING", {
            "appointment_id": appointment_id,
            "slots": [
                {"display": s["scheduled_at"].strftime("%b %d, %I:%M %p"),
                 "raw_dt": s["scheduled_at"].isoformat()}
                for s in slots_raw
            ],
        })
    else:
        wa.send_text(
            appt["phone_number"],
            f"Hi {appt['patient_name'].split()[0]}, we noticed you missed your appointment "
            f"with Dr. {appt['doctor_name']} on {missed_date}. "
            f"Please call us to reschedule at your convenience.",
        )


@celery_app.task(name="app.tasks.noshow_tasks.mark_attended_and_feedback")
def mark_attended_and_feedback(appointment_id: str) -> None:
    """Mark appointment attended and queue post-followup feedback for T+24h."""
    appt = db.fetchone(
        "SELECT patient_id FROM appointments WHERE id = %s", (appointment_id,)
    )
    if not appt:
        return
    db.execute(
        "UPDATE appointments SET status='attended' WHERE id=%s", (appointment_id,)
    )
    graph.update_appointment_status(appointment_id, "attended")
    graph.log_reminder_outcome(str(appt["patient_id"]), appointment_id, "showed_up")

    from app.tasks.reminder_tasks import send_post_followup_feedback
    send_post_followup_feedback.apply_async(
        args=[str(appt["patient_id"]), appointment_id],
        countdown=86400,  # 24 hours after attendance
    )


@celery_app.task(name="app.tasks.noshow_tasks.refresh_risk_scores")
def refresh_risk_scores() -> dict:
    upcoming = db.fetchall(
        """SELECT a.id, a.patient_id FROM appointments
           WHERE status = 'upcoming' AND scheduled_at > NOW()""",
    )
    updated = 0
    for appt in upcoming:
        try:
            score = predict(str(appt["patient_id"]), str(appt["id"]))
            rs.set_risk_score(str(appt["patient_id"]), score)
            updated += 1
        except Exception:
            pass
    return {"updated": updated}
