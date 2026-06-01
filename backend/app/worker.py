from celery import Celery
from celery.schedules import timedelta

from app.config import settings

celery_app = Celery(
    "patient_engagement",
    broker=settings.redis_url,
    backend=settings.redis_url.replace("/0", "/1"),
    include=[
        "app.tasks.discharge_tasks",
        "app.tasks.reminder_tasks",
        "app.tasks.noshow_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        "send-due-reminders": {
            "task": "app.tasks.reminder_tasks.send_due_reminders",
            "schedule": timedelta(minutes=5),
        },
        "detect-noshows": {
            "task": "app.tasks.noshow_tasks.detect_noshows",
            "schedule": timedelta(minutes=10),
        },
        "refresh-risk-scores": {
            "task": "app.tasks.noshow_tasks.refresh_risk_scores",
            "schedule": timedelta(hours=6),
        },
    },
)
