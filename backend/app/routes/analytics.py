"""
Analytics endpoints — aggregated data for the frontend charts.
All queries run against PostgreSQL; results are shaped for Recharts.
Includes /graph-data for force-directed network visualization.
"""
import logging
from datetime import date, timedelta

from fastapi import APIRouter, Query

from app.database import postgres as db

router = APIRouter(prefix="/api/analytics", tags=["analytics"])
logger = logging.getLogger(__name__)


# ── helpers ───────────────────────────────────────────────────

def _date_label(d) -> str:
    """Format a date as 'Jun 01' for chart axes."""
    if isinstance(d, date):
        return d.strftime("%b %d")
    return str(d)


# ── Overview KPIs ─────────────────────────────────────────────

@router.get("/overview")
def get_overview():
    """Headline numbers + basic trend vs previous period."""
    current = db.fetchone("""
        SELECT
            (SELECT COUNT(*) FROM discharge_events
             WHERE discharge_date >= CURRENT_DATE - 30) AS discharges,
            (SELECT ROUND(AVG(rating), 2) FROM feedback_responses
             WHERE rating IS NOT NULL
               AND created_at >= NOW() - INTERVAL '30 days') AS avg_rating,
            (SELECT COUNT(*) FROM appointments
             WHERE status = 'no_show'
               AND scheduled_at >= NOW() - INTERVAL '30 days') AS noshows,
            (SELECT COUNT(*) FROM appointments
             WHERE scheduled_at >= NOW() - INTERVAL '30 days'
               AND status IN ('attended','no_show')) AS total_closed,
            (SELECT COUNT(*) FROM feedback_responses
             WHERE created_at >= NOW() - INTERVAL '30 days') AS responses,
            (SELECT COUNT(*) FROM discharge_events
             WHERE discharge_date >= CURRENT_DATE - 30) AS denom_discharges
    """)

    total_closed = current["total_closed"] or 1
    denom = current["denom_discharges"] or 1
    noshow_rate = round((current["noshows"] or 0) / total_closed * 100, 1)
    response_rate = round((current["responses"] or 0) / denom * 100, 1)

    prev = db.fetchone("""
        SELECT
            (SELECT COUNT(*) FROM discharge_events
             WHERE discharge_date BETWEEN CURRENT_DATE-60 AND CURRENT_DATE-31) AS discharges,
            (SELECT COUNT(*) FROM appointments
             WHERE status = 'no_show'
               AND scheduled_at BETWEEN NOW()-INTERVAL '60 days' AND NOW()-INTERVAL '30 days') AS noshows,
            (SELECT COUNT(*) FROM appointments
             WHERE scheduled_at BETWEEN NOW()-INTERVAL '60 days' AND NOW()-INTERVAL '30 days'
               AND status IN ('attended','no_show')) AS total_closed
    """)
    prev_total = (prev["total_closed"] or 1)
    prev_noshow_rate = round((prev["noshows"] or 0) / prev_total * 100, 1)
    prev_discharges = prev["discharges"] or 0

    def trend(curr, prev_val):
        if prev_val == 0:
            return None
        return round((curr - prev_val) / prev_val * 100, 1)

    return {
        "discharges":   {"value": current["discharges"] or 0,
                         "trend": trend(current["discharges"] or 0, prev_discharges)},
        "avg_rating":   {"value": float(current["avg_rating"] or 0),
                         "trend": None},
        "noshow_rate":  {"value": noshow_rate,
                         "trend": trend(noshow_rate, prev_noshow_rate)},
        "response_rate":{"value": response_rate,
                         "trend": None},
    }


# ── Appointment outcomes (area chart) ─────────────────────────

@router.get("/appointment-outcomes")
def appointment_outcomes(days: int = Query(30, ge=7, le=90)):
    rows = db.fetchall("""
        SELECT
            DATE(scheduled_at) AS day,
            COUNT(*) FILTER (WHERE status = 'attended')  AS attended,
            COUNT(*) FILTER (WHERE status = 'no_show')   AS no_show
        FROM appointments
        WHERE scheduled_at >= NOW() - INTERVAL '1 day' * %s
          AND status IN ('attended', 'no_show')
        GROUP BY 1
        ORDER BY 1
    """, (days,))

    return [
        {"date": _date_label(r["day"]),
         "attended": r["attended"],
         "no_show": r["no_show"]}
        for r in rows
    ]


# ── No-show risk distribution (donut) ────────────────────────

@router.get("/risk-distribution")
def risk_distribution():
    rows = db.fetchall("""
        WITH patient_rates AS (
            SELECT
                patient_id,
                COUNT(*) FILTER (WHERE status = 'no_show')  AS noshows,
                COUNT(*)                                     AS total
            FROM appointments
            WHERE status IN ('attended', 'no_show')
            GROUP BY patient_id
        )
        SELECT
            CASE
                WHEN total = 0                             THEN 'Low'
                WHEN noshows::float / total >= 0.6        THEN 'High'
                WHEN noshows::float / total >= 0.25       THEN 'Medium'
                ELSE 'Low'
            END AS risk,
            COUNT(*) AS count
        FROM patient_rates
        GROUP BY 1
    """)
    order = {"High": 0, "Medium": 1, "Low": 2}
    result = [{"name": r["risk"], "value": r["count"]} for r in rows]
    return sorted(result, key=lambda x: order.get(x["name"], 9))


# ── Complaint categories (horizontal bar) ─────────────────────

@router.get("/complaint-categories")
def complaint_categories():
    rows = db.fetchall("""
        SELECT
            INITCAP(category) AS category,
            COUNT(*)           AS count,
            COUNT(*) FILTER (WHERE urgency_flag) AS urgent
        FROM complaints
        GROUP BY category
        ORDER BY count DESC
    """)
    return [{"category": r["category"],
             "total": r["count"],
             "urgent": r["urgent"]} for r in rows]


# ── Feedback ratings (bar chart) ──────────────────────────────

@router.get("/feedback-ratings")
def feedback_ratings():
    label_map = {1: "Poor", 2: "Okay", 3: "Good", 4: "Excellent"}
    rows = db.fetchall("""
        SELECT rating, COUNT(*) AS count
        FROM feedback_responses
        WHERE rating IS NOT NULL
        GROUP BY rating
        ORDER BY rating
    """)
    # Fill gaps for ratings with 0 responses
    existing = {r["rating"]: r["count"] for r in rows}
    return [
        {"rating": label_map[i], "count": existing.get(i, 0), "value": i}
        for i in range(1, 5)
    ]


# ── Message volume (area chart) ───────────────────────────────

@router.get("/message-volume")
def message_volume(days: int = Query(14, ge=7, le=30)):
    rows = db.fetchall("""
        SELECT
            DATE(sent_at) AS day,
            COUNT(*) FILTER (WHERE direction = 'inbound')  AS inbound,
            COUNT(*) FILTER (WHERE direction = 'outbound') AS outbound
        FROM whatsapp_messages
        WHERE sent_at >= NOW() - INTERVAL '1 day' * %s
        GROUP BY 1
        ORDER BY 1
    """, (days,))
    return [
        {"date": _date_label(r["day"]),
         "inbound": r["inbound"],
         "outbound": r["outbound"]}
        for r in rows
    ]


# ── Language distribution (pie) ───────────────────────────────

@router.get("/language-distribution")
def language_distribution():
    label_map = {"en": "English", "hi": "Hindi", "te": "Telugu"}
    rows = db.fetchall("""
        SELECT language_preference, COUNT(*) AS count
        FROM patients
        GROUP BY language_preference
        ORDER BY count DESC
    """)
    return [
        {"name": label_map.get(r["language_preference"], r["language_preference"]),
         "value": r["count"]}
        for r in rows
    ]


# ── Discharge pipeline status (donut) ────────────────────────

@router.get("/pipeline-status")
def pipeline_status():
    rows = db.fetchall("""
        SELECT pipeline_status AS status, COUNT(*) AS count
        FROM discharge_events
        GROUP BY pipeline_status
        ORDER BY count DESC
    """)
    return [{"name": r["status"].replace("_", " ").title(),
             "value": r["count"]} for r in rows]


# ── Patient risk table ────────────────────────────────────────

@router.get("/patient-risk-table")
def patient_risk_table():
    rows = db.fetchall("""
        SELECT
            p.name,
            p.language_preference,
            COUNT(*) FILTER (WHERE a.status = 'attended')  AS attended,
            COUNT(*) FILTER (WHERE a.status = 'no_show')   AS no_show,
            COUNT(*) FILTER (WHERE a.status = 'upcoming')  AS upcoming,
            COUNT(*)                                        AS total,
            CASE
                WHEN COUNT(*) FILTER (WHERE a.status IN ('attended','no_show')) = 0
                    THEN 'Low'
                WHEN (COUNT(*) FILTER (WHERE a.status = 'no_show'))::float
                     / NULLIF(COUNT(*) FILTER (WHERE a.status IN ('attended','no_show')),0) >= 0.6
                    THEN 'High'
                WHEN (COUNT(*) FILTER (WHERE a.status = 'no_show'))::float
                     / NULLIF(COUNT(*) FILTER (WHERE a.status IN ('attended','no_show')),0) >= 0.25
                    THEN 'Medium'
                ELSE 'Low'
            END AS risk
        FROM patients p
        LEFT JOIN appointments a ON a.patient_id = p.id
        GROUP BY p.id, p.name, p.language_preference
        ORDER BY no_show DESC, total DESC
    """)
    lang_map = {"en": "English", "hi": "Hindi", "te": "Telugu"}
    return [
        {
            "name": r["name"],
            "language": lang_map.get(r["language_preference"], r["language_preference"]),
            "attended": r["attended"],
            "no_show": r["no_show"],
            "upcoming": r["upcoming"],
            "risk": r["risk"],
        }
        for r in rows
    ]


# ── Graph network data (force-directed visualisation) ─────────

@router.get("/graph-data")
def get_graph_data():
    """
    Returns nodes + links for the patient-doctor-family network graph.
    Node types: patient | doctor | family_card
    Link types: appointment | family_member
    """
    RISK_COLOR = {"high": "#ef4444", "medium": "#f59e0b", "low": "#22c55e"}

    # ── Patient nodes ─────────────────────────────────────────
    patients = db.fetchall("""
        WITH stats AS (
            SELECT
                p.id, p.name, p.age, p.gender,
                p.language_preference, p.family_card_id,
                COUNT(*) FILTER (WHERE a.status='attended')  AS attended,
                COUNT(*) FILTER (WHERE a.status='no_show')   AS noshows,
                COUNT(*) FILTER (WHERE a.status='upcoming')  AS upcoming
            FROM patients p
            LEFT JOIN appointments a ON a.patient_id = p.id
            GROUP BY p.id, p.name, p.age, p.gender,
                     p.language_preference, p.family_card_id
        )
        SELECT *,
            CASE
                WHEN (attended + noshows) = 0 THEN 'low'
                WHEN noshows::float / NULLIF(attended+noshows,0) >= 0.6 THEN 'high'
                WHEN noshows::float / NULLIF(attended+noshows,0) >= 0.25 THEN 'medium'
                ELSE 'low'
            END AS risk
        FROM stats
    """)

    # ── Doctor nodes ──────────────────────────────────────────
    doctors = db.fetchall("""
        SELECT d.id, d.name, d.specialty, d.department,
               COUNT(DISTINCT a.patient_id) AS patient_count,
               COUNT(a.id)                  AS total_appts
        FROM doctors d
        JOIN appointments a ON a.doctor_id = d.id
        GROUP BY d.id, d.name, d.specialty, d.department
        HAVING COUNT(a.id) > 0
    """)

    # ── Family card nodes (only multi-patient cards) ──────────
    family_cards = db.fetchall("""
        SELECT fc.id, fc.card_number, COUNT(p.id) AS members
        FROM family_cards fc
        JOIN patients p ON p.family_card_id = fc.id
        GROUP BY fc.id, fc.card_number
        HAVING COUNT(p.id) >= 2
    """)
    fc_ids = {str(r["id"]) for r in family_cards}

    # ── Appointment edges (patient → doctor, aggregated) ──────
    appt_edges = db.fetchall("""
        SELECT patient_id, doctor_id,
               COUNT(*) FILTER (WHERE status='attended')  AS attended,
               COUNT(*) FILTER (WHERE status='no_show')   AS noshows,
               COUNT(*)                                   AS total
        FROM appointments
        WHERE status IN ('attended','no_show','upcoming')
        GROUP BY patient_id, doctor_id
    """)

    # ── Family edges (patient → family card) ──────────────────
    family_edges = db.fetchall("""
        SELECT p.id AS patient_id, p.family_card_id
        FROM patients p
        WHERE p.family_card_id = ANY(%s::uuid[])
    """, (list(fc_ids) if fc_ids else ["00000000-0000-0000-0000-000000000000"],))

    # ── Complaint nodes ───────────────────────────────────────
    complaints = db.fetchall("""
        SELECT id, patient_id, category, urgency_flag,
               LEFT(raw_text, 60) AS snippet
        FROM complaints
        WHERE status = 'open'
    """)

    # ── Complaint edges ───────────────────────────────────────
    complaint_edges = [
        {
            "source": f"p_{c['patient_id']}",
            "target": f"c_{c['id']}",
            "type":   "complaint",
            "color":  "#f97316" if not c["urgency_flag"] else "#dc2626",
            "value":  1,
        }
        for c in complaints
    ]

    # ── Build node list ───────────────────────────────────────
    nodes = []

    for p in patients:
        risk  = p.get("risk", "low")
        total = (p.get("attended") or 0) + (p.get("noshows") or 0)
        nodes.append({
            "id":       f"p_{p['id']}",
            "nodeType": "patient",
            "label":    p["name"],
            "risk":     risk,
            "color":    RISK_COLOR.get(risk, "#94a3b8"),
            "size":     max(5 + total * 1.2, 4),
            "attended": p.get("attended") or 0,
            "noshows":  p.get("noshows")  or 0,
            "upcoming": p.get("upcoming") or 0,
            "language": p.get("language_preference", "en"),
            "age":      p.get("age"),
            "gender":   p.get("gender"),
        })

    for d in doctors:
        nodes.append({
            "id":           f"d_{d['id']}",
            "nodeType":     "doctor",
            "label":        d["name"],
            "department":   d.get("department", ""),
            "specialty":    d.get("specialty", ""),
            "color":        "#3b82f6",
            "size":         max(9 + (d.get("patient_count") or 0) * 0.7, 9),
            "patient_count":d.get("patient_count") or 0,
            "total_appts":  d.get("total_appts") or 0,
        })

    for fc in family_cards:
        nodes.append({
            "id":       f"fc_{fc['id']}",
            "nodeType": "family_card",
            "label":    fc["card_number"],
            "color":    "#8b5cf6",
            "size":     7,
            "members":  fc.get("members") or 0,
        })

    for c in complaints:
        nodes.append({
            "id":       f"c_{c['id']}",
            "nodeType": "complaint",
            "label":    f"{(c.get('category') or '').capitalize()} issue",
            "color":    "#f97316" if not c.get("urgency_flag") else "#dc2626",
            "size":     4,
            "snippet":  c.get("snippet", ""),
            "urgent":   c.get("urgency_flag", False),
        })

    # ── Build link list ───────────────────────────────────────
    links = []

    for e in appt_edges:
        attended = e.get("attended") or 0
        noshows  = e.get("noshows")  or 0
        total    = attended + noshows
        if total > 0:
            rate  = noshows / total
            color = "#ef4444" if rate >= 0.6 else "#f59e0b" if rate >= 0.3 else "#22c55e"
        else:
            color = "#94a3b8"

        links.append({
            "source":   f"p_{e['patient_id']}",
            "target":   f"d_{e['doctor_id']}",
            "type":     "appointment",
            "attended": attended,
            "noshows":  noshows,
            "color":    color,
            "value":    max(e.get("total") or 1, 1),
        })

    for fe in family_edges:
        if str(fe.get("family_card_id")) in fc_ids:
            links.append({
                "source": f"p_{fe['patient_id']}",
                "target": f"fc_{fe['family_card_id']}",
                "type":   "family_member",
                "color":  "#8b5cf6",
                "value":  1,
            })

    links.extend(complaint_edges)

    return {
        "nodes": nodes,
        "links": links,
        "stats": {
            "total_nodes":   len(nodes),
            "total_links":   len(links),
            "patients":      len(patients),
            "doctors":       len(doctors),
            "family_cards":  len(family_cards),
            "open_complaints": len(complaints),
        },
    }
