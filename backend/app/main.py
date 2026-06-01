import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database.postgres import init_pool
from app.services.pdf_generator import ensure_buckets
from app.routes import discharge, patients, appointments, webhook, dashboard, analytics, ml_admin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up — environment: %s", settings.environment)
    init_pool()

    try:
        ensure_buckets()
        logger.info("MinIO buckets ready")
    except Exception as e:
        logger.warning("MinIO not ready yet: %s", e)

    # Auto-train XGBoost model in background if not already trained
    def _auto_train():
        import time
        time.sleep(5)          # wait for DB pool to settle
        try:
            from app.ml.trainer import model_exists, train
            if not model_exists():
                logger.info("No trained model found — auto-training XGBoost…")
                result = train()
                if "error" not in result:
                    logger.info(
                        "Auto-training complete  AUC=%.3f  F1=%.3f",
                        result.get("auc", 0), result.get("f1", 0),
                    )
                else:
                    logger.warning("Auto-training: %s", result["error"])
            else:
                logger.info("ML model already trained — skipping auto-train")
        except Exception as e:
            logger.warning("Auto-training failed: %s", e)

    import threading
    threading.Thread(target=_auto_train, daemon=True).start()

    yield
    logger.info("Shutting down")


app = FastAPI(
    title="Patient Engagement System",
    description="WhatsApp-based patient engagement with AI/ML — Demo",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(patients.router)
app.include_router(discharge.router)
app.include_router(appointments.router)
app.include_router(webhook.router)
app.include_router(dashboard.router)
app.include_router(analytics.router)
app.include_router(ml_admin.router)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "hospital": settings.hospital_name,
        "ollama_model": settings.ollama_model,
    }
