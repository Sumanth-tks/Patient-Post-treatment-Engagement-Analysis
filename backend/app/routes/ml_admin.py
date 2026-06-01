"""
ML administration endpoints.
Train the no-show model, view metrics, run inference on demand.
"""
import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.ml import trainer, noshow_predictor

router = APIRouter(prefix="/api/ml", tags=["ml"])
logger = logging.getLogger(__name__)


@router.post("/train")
def trigger_training(background_tasks: BackgroundTasks):
    """Queue model training as a background task."""
    def _train():
        logger.info("Background model training started")
        result = trainer.train()
        logger.info("Background model training finished: %s", result)

    background_tasks.add_task(_train)
    return {"status": "training_started",
            "message": "Model training queued. Check /api/ml/metrics in ~10 seconds."}


@router.post("/train/sync")
def trigger_training_sync():
    """Run training synchronously (blocks until done). Use for small datasets."""
    result = trainer.train()
    if "error" in result:
        raise HTTPException(400, result["error"])
    return {"status": "completed", "metrics": result}


@router.get("/metrics")
def get_metrics():
    """Return the last training metrics."""
    metrics = trainer.load_metrics()
    if not metrics:
        return {
            "status": "no_model",
            "message": "No trained model found. POST /api/ml/train/sync to train now.",
        }
    return {"status": "ok", "model_exists": trainer.model_exists(), "metrics": metrics}


@router.get("/predict/{patient_id}/{appointment_id}")
def predict_single(patient_id: str, appointment_id: str):
    """Get no-show risk score for a specific appointment."""
    score = noshow_predictor.predict(patient_id, appointment_id)
    label = noshow_predictor.risk_label(score)
    return {
        "patient_id":     patient_id,
        "appointment_id": appointment_id,
        "risk_score":     score,
        "risk_label":     label,
        "model_used":     "xgboost" if trainer.model_exists() else "rule_based",
    }
