"""
Apache AGE graph operations.
All queries use the openCypher dialect via AGE's SQL wrapper.
"""
import json
import logging
from typing import Any

from app.database.postgres import get_db

logger = logging.getLogger(__name__)

GRAPH = "patient_graph"


def _run(cypher: str, params: dict | None = None) -> list[dict]:
    """Execute a Cypher read query and return list of dicts."""
    params_json = json.dumps(params or {})
    sql = f"""
        SELECT * FROM ag_catalog.cypher(
            '{GRAPH}',
            $cypher${cypher}$cypher$,
            '{params_json}'::agtype
        ) AS (result ag_catalog.agtype)
    """
    try:
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute("LOAD 'age'")
                cur.execute("SET search_path = ag_catalog, \"$user\", public")
                cur.execute(sql)
                rows = cur.fetchall()
                return [json.loads(row[0]) if row[0] else {} for row in rows]
    except Exception as e:
        logger.warning("Graph query failed (non-fatal): %s", e)
        return []


def _execute(cypher: str, params: dict | None = None) -> None:
    """Execute a Cypher write query."""
    params_json = json.dumps(params or {})
    sql = f"""
        SELECT * FROM ag_catalog.cypher(
            '{GRAPH}',
            $cypher${cypher}$cypher$,
            '{params_json}'::agtype
        ) AS (v ag_catalog.agtype)
    """
    try:
        with get_db() as conn:
            with conn.cursor() as cur:
                cur.execute("LOAD 'age'")
                cur.execute("SET search_path = ag_catalog, \"$user\", public")
                cur.execute(sql)
    except Exception as e:
        logger.warning("Graph write failed (non-fatal): %s", e)


# ── Node upserts ──────────────────────────────────────────────

def upsert_patient(patient_id: str, name: str, language: str) -> None:
    _execute("""
        MERGE (p:Patient {patient_id: $pid})
        SET p.name = $name, p.language = $lang
    """, {"pid": patient_id, "name": name, "lang": language})


def upsert_family_card(card_id: str, phone: str) -> None:
    _execute("""
        MERGE (fc:FamilyCard {card_id: $cid})
        SET fc.phone = $phone
    """, {"cid": card_id, "phone": phone})


def link_patient_to_card(patient_id: str, card_id: str) -> None:
    _execute("""
        MATCH (p:Patient {patient_id: $pid})
        MATCH (fc:FamilyCard {card_id: $cid})
        MERGE (p)-[:BELONGS_TO]->(fc)
    """, {"pid": patient_id, "cid": card_id})


def upsert_doctor(doctor_id: str, name: str, specialty: str) -> None:
    _execute("""
        MERGE (d:Doctor {doctor_id: $did})
        SET d.name = $name, d.specialty = $spec
    """, {"did": doctor_id, "name": name, "spec": specialty})


def upsert_appointment(
    appt_id: str,
    patient_id: str,
    doctor_id: str,
    scheduled_at: str,
    status: str = "upcoming",
) -> None:
    _execute("""
        MERGE (a:Appointment {appointment_id: $aid})
        SET a.scheduled_at = $scheduled_at, a.status = $status
    """, {"aid": appt_id, "scheduled_at": scheduled_at, "status": status})
    _execute("""
        MATCH (p:Patient {patient_id: $pid})
        MATCH (a:Appointment {appointment_id: $aid})
        MERGE (p)-[:HAS_APPOINTMENT]->(a)
    """, {"pid": patient_id, "aid": appt_id})
    _execute("""
        MATCH (d:Doctor {doctor_id: $did})
        MATCH (a:Appointment {appointment_id: $aid})
        MERGE (a)-[:WITH_DOCTOR]->(d)
    """, {"did": doctor_id, "aid": appt_id})


def update_appointment_status(appt_id: str, status: str) -> None:
    _execute("""
        MATCH (a:Appointment {appointment_id: $aid})
        SET a.status = $status
    """, {"aid": appt_id, "status": status})


def log_complaint(complaint_id: str, patient_id: str, category: str) -> None:
    _execute("""
        MERGE (c:Complaint {complaint_id: $cid})
        SET c.category = $cat
    """, {"cid": complaint_id, "cat": category})
    _execute("""
        MATCH (p:Patient {patient_id: $pid})
        MATCH (c:Complaint {complaint_id: $cid})
        MERGE (p)-[:RAISED_COMPLAINT]->(c)
    """, {"pid": patient_id, "cid": complaint_id})


def log_reminder_outcome(patient_id: str, appt_id: str, outcome: str) -> None:
    _execute("""
        MATCH (p:Patient {patient_id: $pid})
        MATCH (a:Appointment {appointment_id: $aid})
        MERGE (p)-[r:RECEIVED_REMINDER {appointment_id: $aid}]->(a)
        SET r.outcome = $outcome
    """, {"pid": patient_id, "aid": appt_id, "outcome": outcome})


# ── Query helpers ─────────────────────────────────────────────

def get_family_patients(phone: str) -> list[dict]:
    """Return all patients reachable from this phone number via family card."""
    rows = _run("""
        MATCH (fc:FamilyCard {phone: $phone})<-[:BELONGS_TO]-(p:Patient)
        RETURN p.patient_id AS patient_id, p.name AS name, p.language AS language
    """, {"phone": phone})
    return rows


def get_complaint_stats_by_doctor(days: int = 30) -> list[dict]:
    rows = _run("""
        MATCH (p:Patient)-[:RAISED_COMPLAINT]->(c:Complaint)
        MATCH (p)-[:HAS_APPOINTMENT]->(a:Appointment)-[:WITH_DOCTOR]->(d:Doctor)
        RETURN d.name AS doctor, c.category AS category, count(*) AS volume
        ORDER BY volume DESC
    """)
    return rows
