import asyncio
import json
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

from app.database import postgres as db, redis_client as rs
from app.models.schemas import SimulateReply, DemoTrigger
from app.services.conversation_manager import handle_inbound
from app.tasks.discharge_tasks import process_discharge

router = APIRouter(prefix="/api", tags=["dashboard"])
logger = logging.getLogger(__name__)


@router.get("/dashboard/stats")
def get_stats():
    today_start = "CURRENT_DATE"
    stats = db.fetchone(
        f"""SELECT
            (SELECT COUNT(*) FROM patients) AS total_patients,
            (SELECT COUNT(*) FROM discharge_events WHERE discharge_date = CURRENT_DATE) AS discharges_today,
            (SELECT COUNT(*) FROM complaints WHERE status = 'open') AS open_complaints,
            (SELECT COUNT(*) FROM appointments WHERE status = 'upcoming' AND scheduled_at > NOW()) AS upcoming_appointments,
            (SELECT COUNT(*) FROM whatsapp_messages WHERE DATE(sent_at) = CURRENT_DATE) AS messages_today,
            (SELECT COUNT(*) FROM appointments WHERE status = 'no_show' AND DATE(scheduled_at) = CURRENT_DATE) AS noshows_today
        """
    )
    return dict(stats) if stats else {}


@router.get("/dashboard/messages")
def get_recent_messages(limit: int = 30):
    rows = db.fetchall(
        """SELECT wm.id, wm.phone_number, wm.direction, wm.content,
                  wm.message_type, wm.status, wm.sent_at,
                  p.name AS patient_name
           FROM whatsapp_messages wm
           LEFT JOIN patients p ON p.id = wm.patient_id
           ORDER BY wm.sent_at DESC
           LIMIT %s""",
        (limit,),
    )
    return [dict(r) for r in rows]


@router.get("/dashboard/complaints")
def get_complaints(status: str = "open", limit: int = 20):
    rows = db.fetchall(
        """SELECT c.id, c.category, c.urgency_flag, c.status,
                  c.raw_text, c.summary_text, c.created_at,
                  p.name AS patient_name, pn.number AS phone_number
           FROM complaints c
           LEFT JOIN patients p ON p.id = c.patient_id
           LEFT JOIN phone_numbers pn ON pn.id = p.phone_id
           WHERE c.status = %s
           ORDER BY c.urgency_flag DESC, c.created_at DESC
           LIMIT %s""",
        (status, limit),
    )
    return [dict(r) for r in rows]


@router.get("/dashboard/discharges")
def get_recent_discharges(limit: int = 10):
    rows = db.fetchall(
        """SELECT de.id, de.discharge_date, de.primary_diagnosis,
                  de.pipeline_status, de.summary_pdf_url, de.invoice_pdf_url,
                  de.created_at,
                  p.name AS patient_name, pn.number AS phone_number,
                  d.name AS doctor_name
           FROM discharge_events de
           JOIN patients p ON p.id = de.patient_id
           JOIN phone_numbers pn ON pn.id = p.phone_id
           JOIN doctors d ON d.id = de.doctor_id
           ORDER BY de.created_at DESC LIMIT %s""",
        (limit,),
    )
    return [dict(r) for r in rows]


@router.get("/dashboard/stream")
async def event_stream(request):
    """Server-Sent Events for real-time dashboard updates."""
    async def generator():
        # Send recent events as initial load
        for event in rs.get_recent_events(20)[::-1]:
            yield {"data": json.dumps(event)}

        # Subscribe to new events via Redis pub/sub
        pubsub = rs.subscribe_events()
        try:
            while True:
                if await request.is_disconnected():
                    break
                message = pubsub.get_message(ignore_subscribe_messages=True, timeout=0.5)
                if message and message["type"] == "message":
                    yield {"data": message["data"]}
                await asyncio.sleep(0.1)
        finally:
            pubsub.unsubscribe()
            pubsub.close()

    return EventSourceResponse(generator())


# ── Demo controller endpoints ─────────────────────────────────

@router.patch("/dashboard/complaints/{complaint_id}/resolve")
def resolve_complaint(complaint_id: str):
    row = db.fetchone("SELECT id, status FROM complaints WHERE id = %s", (complaint_id,))
    if not row:
        raise HTTPException(404, "Complaint not found")
    from datetime import datetime, timezone
    db.execute(
        "UPDATE complaints SET status='resolved', resolved_at=%s WHERE id=%s",
        (datetime.now(timezone.utc), complaint_id),
    )
    rs.publish_event("complaint_resolved", {"complaint_id": complaint_id})
    return {"id": complaint_id, "status": "resolved"}


@router.post("/demo/simulate-reply")
def simulate_patient_reply(payload: SimulateReply):
    """Inject a fake patient message into the conversation manager for demo."""
    handle_inbound(payload.phone_number, payload.message)
    return {"status": "processed", "phone": payload.phone_number, "message": payload.message}


@router.post("/demo/trigger")
def demo_trigger(payload: DemoTrigger):
    """Trigger specific demo actions by discharge ID."""
    if payload.action == "resend_pdfs":
        process_discharge.delay(payload.discharge_id)
        return {"status": "queued", "action": payload.action}

    if payload.action == "send_feedback":
        from app.tasks.discharge_tasks import send_feedback_request
        row = db.fetchone(
            "SELECT patient_id FROM discharge_events WHERE id = %s",
            (payload.discharge_id,),
        )
        if row:
            send_feedback_request.delay(str(row["patient_id"]), payload.discharge_id)
        return {"status": "queued", "action": payload.action}

    if payload.action == "simulate_noshow":
        row = db.fetchone(
            """SELECT a.id FROM appointments a
               JOIN discharge_events de ON de.patient_id = a.patient_id
               WHERE de.id = %s AND a.status = 'upcoming'
               ORDER BY a.scheduled_at ASC LIMIT 1""",
            (payload.discharge_id,),
        )
        if row:
            from app.tasks.noshow_tasks import handle_noshow
            db.execute(
                "UPDATE appointments SET status = 'no_show' WHERE id = %s",
                (str(row["id"]),),
            )
            handle_noshow.delay(str(row["id"]))
        return {"status": "queued", "action": payload.action}

    return {"status": "unknown_action"}
