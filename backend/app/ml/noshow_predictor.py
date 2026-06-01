"""
No-show risk predictor.
Uses trained XGBoost model when available, falls back to rule-based scoring.
"""
import logging

from app.database import postgres as db

logger = logging.getLogger(__name__)


def predict(patient_id: str, appointment_id: str) -> float:
    """Return risk score 0.0 – 1.0. Higher = more likely to no-show."""
    try:
        score = _ml_predict(patient_id, appointment_id)
        if score is not None:
            return score
    except Exception as e:
        logger.debug("ML predictor unavailable: %s — using rule-based", e)
    return _rule_based(patient_id, appointment_id)


def _ml_predict(patient_id: str, appointment_id: str) -> float | None:
    from app.ml.trainer import model_exists, load_model
    from app.ml.feature_engineer import extract_for_inference, FEATURE_COLS

    if not model_exists():
        return None

    model = load_model()
    if model is None:
        return None

    df = extract_for_inference(patient_id, appointment_id)
    if df.empty:
        return None

    prob = float(model.predict_proba(df[FEATURE_COLS].fillna(0))[0][1])
    return round(prob, 3)


def _rule_based(patient_id: str, appointment_id: str) -> float:
    score = 0.30

    history = db.fetchone("""
        SELECT
            COUNT(*) FILTER (WHERE status='no_show')  AS noshows,
            COUNT(*) FILTER (WHERE status='attended') AS attended,
            COUNT(*) AS total
        FROM appointments
        WHERE patient_id = %s AND id != %s
          AND status IN ('no_show','attended')
    """, (patient_id, appointment_id))

    if history and history["total"] and history["total"] > 0:
        noshow_rate = history["noshows"] / history["total"]
        score = 0.25 + noshow_rate * 0.55

    appt = db.fetchone(
        "SELECT scheduled_at, created_at, appointment_type FROM appointments WHERE id = %s",
        (appointment_id,),
    )
    if appt:
        if appt["scheduled_at"] and appt["created_at"]:
            lead = max((appt["scheduled_at"] - appt["created_at"]).days, 0)
            if lead > 21:  score = min(score + 0.10, 1.0)
            elif lead > 10: score = min(score + 0.05, 1.0)

        if appt["scheduled_at"]:
            dow = appt["scheduled_at"].weekday()
            if dow in (0, 4):  # Monday, Friday
                score = min(score + 0.05, 1.0)

    family = db.fetchone("""
        SELECT ROUND(
            AVG(CASE WHEN a2.status='attended' THEN 1.0 ELSE 0.0 END)::numeric, 3
        ) AS reliability
        FROM patients p2
        JOIN appointments a2 ON a2.patient_id = p2.id
        WHERE p2.family_card_id = (
            SELECT family_card_id FROM patients WHERE id = %s
        )
        AND p2.id != %s
        AND a2.status IN ('no_show','attended')
    """, (patient_id, patient_id))

    if family and family["reliability"] is not None:
        score = max(score - float(family["reliability"]) * 0.08, 0.05)

    return round(min(max(score, 0.0), 1.0), 3)


def risk_label(score: float) -> str:
    if score >= 0.65:
        return "high"
    if score >= 0.40:
        return "medium"
    return "low"
