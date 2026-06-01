import logging
from datetime import datetime, timedelta, timezone

from app.worker import celery_app
from app.database import postgres as db, redis_client as rs, graph
from app.services.whatsapp import get_whatsapp
from app.services.classifier_service import get_best_send_hour
from app.ml.noshow_predictor import predict, risk_label

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.reminder_tasks.send_due_reminders")
def send_due_reminders() -> dict:
    now  = datetime.now(timezone.utc)
    sent = 0

    windows = [
        ("7d",  now + timedelta(days=6, hours=20), now + timedelta(days=7, hours=4)),
        ("24h", now + timedelta(hours=23),          now + timedelta(hours=25)),
        ("2h",  now + timedelta(hours=1, minutes=45), now + timedelta(hours=2, minutes=15)),
    ]

    for label, win_start, win_end in windows:
        appointments = db.fetchall("""
            SELECT a.id, a.patient_id, a.scheduled_at,
                   p.name   AS patient_name,
                   p.language_preference,
                   pn.number AS phone_number,
                   d.name   AS doctor_name, d.department
            FROM appointments a
            JOIN patients p ON p.id = a.patient_id
            JOIN phone_numbers pn ON pn.id = p.phone_id
            JOIN doctors d ON d.id = a.doctor_id
            WHERE a.status = 'upcoming'
              AND a.scheduled_at BETWEEN %s AND %s
              AND NOT EXISTS (
                  SELECT 1 FROM reminder_logs rl
                  WHERE rl.appointment_id = a.id
                    AND rl.reminder_type  = %s
              )
        """, (win_start, win_end, label))

        for appt in appointments:
            try:
                pid  = str(appt["patient_id"])
                risk = predict(pid, str(appt["id"]))
                rs.set_risk_score(pid, risk)

                # Skip 7-day reminder for low-risk patients
                if label == "7d" and risk_label(risk) == "low":
                    continue

                # Phase 2: send-time optimisation
                # (only adjust when scheduling is flexible — 7d window)
                if label == "7d":
                    best_hour = get_best_send_hour(pid)
                    current_hour = datetime.now(timezone.utc).hour
                    # Only reschedule if best hour differs by more than 2h
                    if abs(best_hour - current_hour) > 2:
                        delay = (best_hour - current_hour) % 24 * 3600
                        send_reminder_at_best_time.apply_async(
                            args=[str(appt["id"])],
                            countdown=delay,
                        )
                        continue

                wa = get_whatsapp()
                wa.send_reminder(
                    to=appt["phone_number"],
                    patient_name=appt["patient_name"],
                    doctor_name=appt["doctor_name"],
                    department=appt["department"],
                    scheduled_at=appt["scheduled_at"].strftime("%d %b %Y, %I:%M %p"),
                    reminder_type=label,
                )

                db.execute(
                    """INSERT INTO reminder_logs
                       (patient_id, appointment_id, reminder_type)
                       VALUES (%s, %s, %s)""",
                    (pid, str(appt["id"]), label),
                )

                rs.publish_event("reminder_sent", {
                    "patient_name":  appt["patient_name"],
                    "reminder_type": label,
                    "risk":          risk,
                })
                sent += 1

            except Exception as e:
                logger.error("Reminder failed for appt %s: %s", appt["id"], e)

    logger.info("Reminders sent this cycle: %d", sent)
    return {"sent": sent}


@celery_app.task(name="app.tasks.reminder_tasks.send_reminder_at_best_time")
def send_reminder_at_best_time(appointment_id: str) -> None:
    """Delayed reminder sent at patient's optimal engagement hour."""
    appt = db.fetchone("""
        SELECT a.*, p.name AS patient_name, pn.number AS phone_number,
               d.name AS doctor_name, d.department
        FROM appointments a
        JOIN patients p ON p.id = a.patient_id
        JOIN phone_numbers pn ON pn.id = p.phone_id
        JOIN doctors d ON d.id = a.doctor_id
        WHERE a.id = %s AND a.status = 'upcoming'
    """, (appointment_id,))

    if not appt:
        return

    wa = get_whatsapp()
    wa.send_reminder(
        to=appt["phone_number"],
        patient_name=appt["patient_name"],
        doctor_name=appt["doctor_name"],
        department=appt["department"],
        scheduled_at=appt["scheduled_at"].strftime("%d %b %Y, %I:%M %p"),
        reminder_type="7d",
    )
    db.execute(
        "INSERT INTO reminder_logs (patient_id, appointment_id, reminder_type) VALUES (%s,%s,'7d')",
        (str(appt["patient_id"]), appointment_id),
    )


@celery_app.task(name="app.tasks.reminder_tasks.send_post_followup_feedback")
def send_post_followup_feedback(patient_id: str, appointment_id: str) -> None:
    """Phase 2: Send feedback request 24h after an attended follow-up appointment."""
    patient = db.fetchone("""
        SELECT p.name, pn.number
        FROM patients p JOIN phone_numbers pn ON pn.id = p.phone_id
        WHERE p.id = %s
    """, (patient_id,))

    if not patient:
        return

    wa = get_whatsapp()
    wa.send_numbered_options(
        patient["number"],
        f"Hi {patient['name'].split()[0]}! We hope your follow-up appointment went well.\n"
        f"How would you rate your overall experience today?",
        ["Poor", "Okay", "Good", "Excellent"],
    )

    rs.update_session_state(patient["number"], "AWAITING_FEEDBACK",
                            {"discharge_id": None})
    rs.publish_event("post_followup_feedback_sent", {"patient_id": patient_id})
