import uuid
import logging

from fastapi import APIRouter, HTTPException, BackgroundTasks

from app.database import postgres as db, graph
from app.models.schemas import DischargeCreate
from app.routes.patients import _get_or_create_phone, _get_or_create_family_card
from app.tasks.discharge_tasks import process_discharge

router = APIRouter(prefix="/api/discharge", tags=["discharge"])
logger = logging.getLogger(__name__)


@router.post("", status_code=202, response_model=dict)
def submit_discharge(payload: DischargeCreate):
    # ── Resolve or create patient ─────────────────────────────
    if payload.patient_id:
        patient_row = db.fetchone(
            "SELECT id, name, language_preference FROM patients WHERE id = %s",
            (payload.patient_id,),
        )
        if not patient_row:
            raise HTTPException(404, "Patient not found")
        patient_id = str(patient_row["id"])
    elif payload.patient:
        phone_id = _get_or_create_phone(payload.patient.phone)
        family_card_id = _get_or_create_family_card(phone_id, payload.patient.family_card_id)
        reg_num = f"REG{str(uuid.uuid4())[:8].upper()}"
        row = db.execute_returning(
            """INSERT INTO patients
               (registration_number, name, dob, age, gender, address,
                phone_id, family_card_id, language_preference)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
               RETURNING id""",
            (reg_num, payload.patient.name, payload.patient.dob, payload.patient.age,
             payload.patient.gender, payload.patient.address,
             phone_id, family_card_id, payload.patient.language_preference),
        )
        patient_id = str(row["id"])
        graph.upsert_patient(patient_id, payload.patient.name, payload.patient.language_preference)
        if family_card_id:
            graph.upsert_family_card(family_card_id, payload.patient.phone)
            graph.link_patient_to_card(patient_id, family_card_id)
    else:
        raise HTTPException(422, "Provide either patient_id or patient object")

    # ── Resolve doctor ────────────────────────────────────────
    doctor = db.fetchone(
        "SELECT id, name, specialty, department FROM doctors WHERE id = %s",
        (payload.appointment.doctor_id,),
    )
    if not doctor:
        raise HTTPException(404, "Doctor not found")

    graph.upsert_doctor(str(doctor["id"]), doctor["name"], doctor["specialty"])

    # ── Create discharge event ────────────────────────────────
    discharge_row = db.execute_returning(
        """INSERT INTO discharge_events
           (patient_id, doctor_id, admission_date, discharge_date,
            primary_diagnosis, icd_code, secondary_diagnoses,
            procedures_performed, discharge_condition, instructions,
            warning_signs, activity_restrictions, dietary_instructions,
            pipeline_status)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'queued')
           RETURNING id""",
        (patient_id, str(doctor["id"]), payload.admission_date, payload.discharge_date,
         payload.primary_diagnosis, payload.icd_code, payload.secondary_diagnoses,
         payload.procedures_performed, payload.discharge_condition, payload.instructions,
         payload.warning_signs, payload.activity_restrictions, payload.dietary_instructions),
    )
    discharge_id = str(discharge_row["id"])

    # ── Medications ───────────────────────────────────────────
    for med in payload.medications:
        db.execute(
            """INSERT INTO medications_prescribed
               (discharge_id, drug_name, dose, frequency, duration_days, instructions)
               VALUES (%s,%s,%s,%s,%s,%s)""",
            (discharge_id, med.drug_name, med.dose, med.frequency,
             med.duration_days, med.instructions),
        )

    # ── Create appointment ────────────────────────────────────
    appt_row = db.execute_returning(
        """INSERT INTO appointments
           (patient_id, doctor_id, scheduled_at, appointment_type, status)
           VALUES (%s,%s,%s,%s,'upcoming')
           RETURNING id""",
        (patient_id, str(doctor["id"]), payload.appointment.scheduled_at,
         payload.appointment.appointment_type),
    )
    appt_id = str(appt_row["id"])
    graph.upsert_appointment(
        appt_id, patient_id, str(doctor["id"]),
        payload.appointment.scheduled_at.isoformat(),
    )

    # ── Invoice ───────────────────────────────────────────────
    inv_num = f"INV{str(uuid.uuid4())[:8].upper()}"
    invoice_row = db.execute_returning(
        """INSERT INTO invoices
           (discharge_id, invoice_number, total_amount, paid_amount, balance, payment_status)
           VALUES (%s,%s,%s,%s,%s,%s)
           RETURNING id""",
        (discharge_id, inv_num, payload.invoice.total_amount, payload.invoice.paid_amount,
         payload.invoice.balance, payload.invoice.payment_status),
    )
    invoice_id = str(invoice_row["id"])

    for item in payload.invoice.items:
        db.execute(
            "INSERT INTO invoice_items (invoice_id, description, quantity, rate, amount) VALUES (%s,%s,%s,%s,%s)",
            (invoice_id, item.description, item.quantity, item.rate, item.amount),
        )

    # ── Queue pipeline ────────────────────────────────────────
    process_discharge.delay(discharge_id)
    logger.info("Queued discharge pipeline for %s", discharge_id)

    return {
        "discharge_id": discharge_id,
        "patient_id": patient_id,
        "appointment_id": appt_id,
        "invoice_id": invoice_id,
        "status": "queued",
        "message": "Discharge accepted. PDF generation and WhatsApp delivery in progress.",
    }


@router.get("", response_model=list[dict])
def list_discharges(limit: int = 20):
    rows = db.fetchall(
        """SELECT de.id, de.discharge_date, de.primary_diagnosis,
                  de.pipeline_status, de.summary_pdf_url, de.invoice_pdf_url,
                  de.created_at,
                  p.name AS patient_name, p.id AS patient_id,
                  pn.number AS phone_number,
                  d.name AS doctor_name
           FROM discharge_events de
           JOIN patients p ON p.id = de.patient_id
           JOIN phone_numbers pn ON pn.id = p.phone_id
           JOIN doctors d ON d.id = de.doctor_id
           ORDER BY de.created_at DESC
           LIMIT %s""",
        (limit,),
    )
    return [dict(r) for r in rows]


@router.get("/{discharge_id}", response_model=dict)
def get_discharge(discharge_id: str):
    row = db.fetchone(
        """SELECT de.*, p.name AS patient_name, pn.number AS phone_number,
                  d.name AS doctor_name
           FROM discharge_events de
           JOIN patients p ON p.id = de.patient_id
           JOIN phone_numbers pn ON pn.id = p.phone_id
           JOIN doctors d ON d.id = de.doctor_id
           WHERE de.id = %s""",
        (discharge_id,),
    )
    if not row:
        raise HTTPException(404, "Discharge not found")
    meds = db.fetchall(
        "SELECT * FROM medications_prescribed WHERE discharge_id = %s", (discharge_id,)
    )
    result = dict(row)
    result["medications"] = [dict(m) for m in meds]
    return result
