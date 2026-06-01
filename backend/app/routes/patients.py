import uuid
import logging

from fastapi import APIRouter, HTTPException

from app.database import postgres as db, graph
from app.models.schemas import PatientCreate, PatientOut

router = APIRouter(prefix="/api/patients", tags=["patients"])
logger = logging.getLogger(__name__)


def _get_or_create_phone(number: str) -> str:
    row = db.fetchone("SELECT id FROM phone_numbers WHERE number = %s", (number,))
    if row:
        return str(row["id"])
    new = db.execute_returning(
        "INSERT INTO phone_numbers (number, whatsapp_opt_in) VALUES (%s, TRUE) RETURNING id",
        (number,),
    )
    return str(new["id"])


def _get_or_create_family_card(phone_id: str, family_card_id: str | None) -> str | None:
    if family_card_id:
        return family_card_id
    existing = db.fetchone(
        "SELECT id FROM family_cards WHERE primary_phone_id = %s", (phone_id,)
    )
    if existing:
        return str(existing["id"])
    card_number = f"FC{str(uuid.uuid4())[:8].upper()}"
    new = db.execute_returning(
        "INSERT INTO family_cards (card_number, primary_phone_id) VALUES (%s, %s) RETURNING id",
        (card_number, phone_id),
    )
    return str(new["id"]) if new else None


@router.post("", response_model=dict, status_code=201)
def create_patient(payload: PatientCreate):
    phone_id = _get_or_create_phone(payload.phone)
    family_card_id = _get_or_create_family_card(phone_id, payload.family_card_id)
    reg_num = f"REG{str(uuid.uuid4())[:8].upper()}"

    row = db.execute_returning(
        """INSERT INTO patients
           (registration_number, name, dob, age, gender, address,
            phone_id, family_card_id, language_preference)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
           RETURNING id""",
        (reg_num, payload.name, payload.dob, payload.age, payload.gender,
         payload.address, phone_id, family_card_id, payload.language_preference),
    )
    patient_id = str(row["id"])

    graph.upsert_patient(patient_id, payload.name, payload.language_preference)
    if family_card_id:
        graph.upsert_family_card(family_card_id, payload.phone)
        graph.link_patient_to_card(patient_id, family_card_id)

    return {"id": patient_id, "registration_number": reg_num}


@router.get("", response_model=list[dict])
def list_patients(limit: int = 50, offset: int = 0):
    rows = db.fetchall(
        """SELECT p.id, p.registration_number, p.name, p.age, p.gender,
                  p.language_preference, pn.number AS phone_number,
                  f.card_number AS family_card
           FROM patients p
           LEFT JOIN phone_numbers pn ON pn.id = p.phone_id
           LEFT JOIN family_cards f ON f.id = p.family_card_id
           ORDER BY p.created_at DESC
           LIMIT %s OFFSET %s""",
        (limit, offset),
    )
    return [dict(r) for r in rows]


@router.get("/{patient_id}", response_model=dict)
def get_patient(patient_id: str):
    row = db.fetchone(
        """SELECT p.*, pn.number AS phone_number, f.card_number AS family_card
           FROM patients p
           LEFT JOIN phone_numbers pn ON pn.id = p.phone_id
           LEFT JOIN family_cards f ON f.id = p.family_card_id
           WHERE p.id = %s""",
        (patient_id,),
    )
    if not row:
        raise HTTPException(404, "Patient not found")
    return dict(row)


@router.get("/{patient_id}/appointments", response_model=list[dict])
def get_patient_appointments(patient_id: str):
    rows = db.fetchall(
        """SELECT a.*, d.name AS doctor_name, d.department
           FROM appointments a JOIN doctors d ON d.id = a.doctor_id
           WHERE a.patient_id = %s
           ORDER BY a.scheduled_at DESC""",
        (patient_id,),
    )
    return [dict(r) for r in rows]
