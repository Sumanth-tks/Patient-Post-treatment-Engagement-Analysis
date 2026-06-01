import redis
import json
import logging
from typing import Any
from datetime import datetime

from app.config import settings

logger = logging.getLogger(__name__)

_client: redis.Redis | None = None

SESSION_TTL = 1800      # 30 minutes
RISK_SCORE_TTL = 86400  # 24 hours
EVENT_STREAM_MAX = 200  # keep last 200 dashboard events


def get_client() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url, decode_responses=True)
    return _client


# ── Session management ────────────────────────────────────────

def get_session(phone: str) -> dict | None:
    raw = get_client().get(f"session:{phone}")
    return json.loads(raw) if raw else None


def set_session(phone: str, data: dict) -> None:
    get_client().setex(
        f"session:{phone}",
        SESSION_TTL,
        json.dumps(data),
    )


def clear_session(phone: str) -> None:
    get_client().delete(f"session:{phone}")


def update_session_state(phone: str, state: str, context: dict | None = None) -> None:
    session = get_session(phone) or {}
    session["state"] = state
    if context:
        session.setdefault("context", {}).update(context)
    set_session(phone, session)


# ── Risk score cache ──────────────────────────────────────────

def set_risk_score(patient_id: str, score: float) -> None:
    get_client().setex(
        f"risk:{patient_id}",
        RISK_SCORE_TTL,
        str(score),
    )


def get_risk_score(patient_id: str) -> float | None:
    val = get_client().get(f"risk:{patient_id}")
    return float(val) if val is not None else None


# ── Dashboard event stream ────────────────────────────────────

def publish_event(event_type: str, payload: dict) -> None:
    event = json.dumps({
        "type": event_type,
        "payload": payload,
        "ts": datetime.utcnow().isoformat(),
    })
    r = get_client()
    r.lpush("dashboard:events", event)
    r.ltrim("dashboard:events", 0, EVENT_STREAM_MAX - 1)
    r.publish("dashboard:channel", event)


def get_recent_events(count: int = 50) -> list[dict]:
    raw_list = get_client().lrange("dashboard:events", 0, count - 1)
    return [json.loads(e) for e in raw_list]


def subscribe_events():
    """Returns a Redis pubsub object subscribed to the dashboard channel."""
    ps = get_client().pubsub()
    ps.subscribe("dashboard:channel")
    return ps
