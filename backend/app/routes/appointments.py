import logging

from fastapi import APIRouter, HTTPException

from app.database import postgres as db, graph

router = APIRouter(prefix="/api/appointments", tags=["appointments"])
logger = logging.getLogger(__name__)


@router.get("", response_model=list[dict])
def list_appointments(status: str | None = None, limit: int = 30):
    query = """
        SELECT a.id, a.patient_id, a.scheduled_at, a.appointment_type, a.status,
               p.name AS patient_name, pn.number AS phone_number,
               d.name AS doctor_name, d.department
        FROM appointments a
        JOIN patients p ON p.id = a.patient_id
        JOIN phone_numbers pn ON pn.id = p.phone_id
        JOIN doctors d ON d.id = a.doctor_id
    """
    params: list = []
    if status:
        query += " WHERE a.status = %s"
        params.append(status)
    query += " ORDER BY a.scheduled_at ASC LIMIT %s"
    params.append(limit)
    rows = db.fetchall(query, tuple(params))
    return [dict(r) for r in rows]


@router.patch("/{appointment_id}/status")
def update_status(appointment_id: str, status: str):
    allowed = {"upcoming", "attended", "no_show", "cancelled", "available"}
    if status not in allowed:
        raise HTTPException(400, f"Status must be one of: {allowed}")
    db.execute(
        "UPDATE appointments SET status = %s WHERE id = %s",
        (status, appointment_id),
    )
    graph.update_appointment_status(appointment_id, status)
    return {"id": appointment_id, "status": status}


@router.get("/doctors", response_model=list[dict])
def list_doctors():
    rows = db.fetchall(
        "SELECT id, name, specialty, department FROM doctors ORDER BY name"
    )
    return [dict(r) for r in rows]
