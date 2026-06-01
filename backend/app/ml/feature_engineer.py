"""
Feature extraction for no-show prediction.
Pulls from PostgreSQL and returns a pandas DataFrame
ready for XGBoost training or inference.
"""
import logging
import pandas as pd
import numpy as np

from app.database.postgres import fetchall, fetchone

logger = logging.getLogger(__name__)

FEATURE_COLS = [
    "hist_noshow_rate", "prev_count", "lead_days",
    "dow", "hour", "age", "is_male", "lang_code",
    "appt_type_code", "family_reliability", "had_24h_reminder",
]

APPT_TYPE_MAP  = {"review": 0, "opd": 1, "lab": 2, "procedure": 3}
LANG_MAP       = {"en": 0, "hi": 1, "te": 2}


def extract_for_training() -> pd.DataFrame:
    """Return feature matrix + label for all completed appointments."""
    rows = fetchall("""
        SELECT
            a.id                                                   AS appt_id,
            a.patient_id,
            a.status,
            a.appointment_type,
            a.scheduled_at,
            a.created_at                                           AS booked_at,
            p.age,
            p.gender,
            p.language_preference,
            p.family_card_id,

            -- Historical no-show rate (excluding this appointment)
            COALESCE((
                SELECT ROUND(
                    COUNT(*) FILTER (WHERE a2.status='no_show')::numeric /
                    NULLIF(COUNT(*),0)
                , 3)
                FROM appointments a2
                WHERE a2.patient_id = a.patient_id
                  AND a2.id != a.id
                  AND a2.status IN ('no_show','attended')
            ), 0.0)                                                AS hist_noshow_rate,

            -- Number of previous completed appointments
            COALESCE((
                SELECT COUNT(*)
                FROM appointments a2
                WHERE a2.patient_id = a.patient_id
                  AND a2.id != a.id
                  AND a2.status IN ('no_show','attended')
            ), 0)                                                  AS prev_count,

            -- Family reliability
            COALESCE((
                SELECT ROUND(AVG(
                    CASE WHEN a3.status='attended' THEN 1.0 ELSE 0.0 END
                )::numeric, 3)
                FROM patients p2
                JOIN appointments a3 ON a3.patient_id = p2.id
                WHERE p2.family_card_id = p.family_card_id
                  AND p2.id != p.id
                  AND a3.status IN ('no_show','attended')
                  AND p.family_card_id IS NOT NULL
            ), 0.5)                                                AS family_reliability,

            -- 24h reminder sent?
            CASE WHEN EXISTS (
                SELECT 1 FROM reminder_logs rl
                WHERE rl.appointment_id = a.id
                  AND rl.reminder_type = '24h'
            ) THEN 1 ELSE 0 END                                   AS had_24h_reminder

        FROM appointments a
        JOIN patients p ON p.id = a.patient_id
        WHERE a.status IN ('attended', 'no_show')
        ORDER BY a.scheduled_at
    """)

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame([dict(r) for r in rows])

    # Derived features
    df["lead_days"] = (
        (pd.to_datetime(df["scheduled_at"]) - pd.to_datetime(df["booked_at"]))
        .dt.total_seconds() / 86400
    ).clip(lower=0).round(1)

    df["dow"]  = pd.to_datetime(df["scheduled_at"]).dt.dayofweek
    df["hour"] = pd.to_datetime(df["scheduled_at"]).dt.hour
    df["age"]  = pd.to_numeric(df["age"], errors="coerce").fillna(40)
    df["is_male"] = (df["gender"] == "Male").astype(int)
    df["lang_code"]      = df["language_preference"].map(LANG_MAP).fillna(0).astype(int)
    df["appt_type_code"] = df["appointment_type"].map(APPT_TYPE_MAP).fillna(0).astype(int)
    df["label"] = (df["status"] == "no_show").astype(int)

    for col in ["hist_noshow_rate", "family_reliability"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["prev_count"]       = pd.to_numeric(df["prev_count"],       errors="coerce").fillna(0)
    df["had_24h_reminder"] = pd.to_numeric(df["had_24h_reminder"], errors="coerce").fillna(0)

    return df


def extract_for_inference(patient_id: str, appointment_id: str) -> pd.DataFrame:
    """Return a single-row DataFrame for live prediction."""
    row = fetchone("""
        SELECT
            a.id, a.patient_id, a.appointment_type,
            a.scheduled_at, a.created_at AS booked_at,
            p.age, p.gender, p.language_preference, p.family_card_id,
            COALESCE((
                SELECT ROUND(
                    COUNT(*) FILTER (WHERE a2.status='no_show')::numeric /
                    NULLIF(COUNT(*),0)
                ,3)
                FROM appointments a2
                WHERE a2.patient_id = a.patient_id AND a2.id != a.id
                  AND a2.status IN ('no_show','attended')
            ),0.0) AS hist_noshow_rate,
            COALESCE((
                SELECT COUNT(*) FROM appointments a2
                WHERE a2.patient_id = a.patient_id AND a2.id != a.id
                  AND a2.status IN ('no_show','attended')
            ),0) AS prev_count,
            COALESCE((
                SELECT ROUND(AVG(
                    CASE WHEN a3.status='attended' THEN 1.0 ELSE 0.0 END
                )::numeric,3)
                FROM patients p2
                JOIN appointments a3 ON a3.patient_id = p2.id
                WHERE p2.family_card_id = p.family_card_id
                  AND p2.id != p.id
                  AND a3.status IN ('no_show','attended')
                  AND p.family_card_id IS NOT NULL
            ),0.5) AS family_reliability,
            CASE WHEN EXISTS (
                SELECT 1 FROM reminder_logs rl
                WHERE rl.appointment_id = a.id AND rl.reminder_type='24h'
            ) THEN 1 ELSE 0 END AS had_24h_reminder
        FROM appointments a JOIN patients p ON p.id = a.patient_id
        WHERE a.id = %s AND a.patient_id = %s
    """, (appointment_id, patient_id))

    if not row:
        return pd.DataFrame()

    d = dict(row)
    import datetime
    scheduled = d["scheduled_at"]
    booked    = d["booked_at"]
    lead      = max((scheduled - booked).total_seconds() / 86400, 0) if scheduled and booked else 7.0

    return pd.DataFrame([{
        "hist_noshow_rate":   float(d.get("hist_noshow_rate") or 0),
        "prev_count":         int(d.get("prev_count") or 0),
        "lead_days":          round(lead, 1),
        "dow":                scheduled.weekday() if scheduled else 1,
        "hour":               scheduled.hour if scheduled else 10,
        "age":                int(d.get("age") or 40),
        "is_male":            1 if d.get("gender") == "Male" else 0,
        "lang_code":          LANG_MAP.get(d.get("language_preference", "en"), 0),
        "appt_type_code":     APPT_TYPE_MAP.get(d.get("appointment_type", "review"), 0),
        "family_reliability": float(d.get("family_reliability") or 0.5),
        "had_24h_reminder":   int(d.get("had_24h_reminder") or 0),
    }])
