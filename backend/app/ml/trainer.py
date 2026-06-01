"""
XGBoost no-show prediction model trainer.
Run via POST /api/ml/train or directly: python -m app.ml.trainer
"""
import json
import logging
from pathlib import Path

import joblib
import numpy as np

logger = logging.getLogger(__name__)

MODEL_PATH   = Path(__file__).parent / "models" / "noshow_model.pkl"
METRICS_PATH = Path(__file__).parent / "models" / "metrics.json"


def train() -> dict:
    """
    Train XGBoost on historical appointment data.
    Returns metrics dict. Saves model + metrics to disk.
    """
    try:
        import xgboost as xgb
        import pandas as pd
        from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
        from sklearn.metrics import (
            accuracy_score, roc_auc_score,
            precision_score, recall_score, f1_score,
        )
    except ImportError as e:
        return {"error": f"Missing dependency: {e}. Add xgboost to requirements.txt"}

    from app.ml.feature_engineer import extract_for_training, FEATURE_COLS

    df = extract_for_training()

    if df.empty or len(df) < 10:
        msg = f"Not enough data to train. Found {len(df)} rows, need ≥10."
        logger.warning(msg)
        return {"error": msg, "n_rows": len(df)}

    X = df[FEATURE_COLS].fillna(0).astype(float)
    y = df["label"]

    noshow_count  = int(y.sum())
    attended_count = int((y == 0).sum())

    # Handle class imbalance
    scale_pos_weight = attended_count / max(noshow_count, 1)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

    if len(df) < 20:
        # Too small for a proper split — use all data for training
        model = xgb.XGBClassifier(
            n_estimators=50,
            max_depth=3,
            learning_rate=0.1,
            scale_pos_weight=scale_pos_weight,
            use_label_encoder=False,
            eval_metric="logloss",
            random_state=42,
            verbosity=0,
        )
        model.fit(X, y)
        y_pred = model.predict(X)
        y_prob = model.predict_proba(X)[:, 1]
        metrics = {
            "note":      "Trained on all data (< 20 rows). Metrics are training metrics.",
            "n_total":   len(df),
            "n_noshow":  noshow_count,
            "n_attended":attended_count,
            "accuracy":  round(float(accuracy_score(y, y_pred)), 4),
            "auc":       round(float(roc_auc_score(y, y_prob)) if y.nunique() > 1 else 0.5, 4),
            "precision": round(float(precision_score(y, y_pred, zero_division=0)), 4),
            "recall":    round(float(recall_score(y, y_pred, zero_division=0)), 4),
            "f1":        round(float(f1_score(y, y_pred, zero_division=0)), 4),
            "feature_importance": {
                col: round(float(imp), 4)
                for col, imp in zip(FEATURE_COLS, model.feature_importances_)
            },
        }
    else:
        # Proper train/test split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42,
            stratify=y if y.nunique() > 1 else None,
        )

        model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            scale_pos_weight=scale_pos_weight,
            use_label_encoder=False,
            eval_metric="logloss",
            random_state=42,
            verbosity=0,
        )
        model.fit(
            X_train, y_train,
            eval_set=[(X_test, y_test)],
            verbose=False,
        )

        y_pred = model.predict(X_test)
        y_prob = model.predict_proba(X_test)[:, 1]

        cv_auc = 0.5
        if y.nunique() > 1 and len(df) >= 30:
            cv = StratifiedKFold(n_splits=min(3, noshow_count), shuffle=True, random_state=42)
            cv_scores = cross_val_score(model, X, y, cv=cv, scoring="roc_auc")
            cv_auc = round(float(cv_scores.mean()), 4)

        metrics = {
            "n_total":    len(df),
            "n_train":    len(X_train),
            "n_test":     len(X_test),
            "n_noshow":   noshow_count,
            "n_attended": attended_count,
            "accuracy":   round(float(accuracy_score(y_test, y_pred)), 4),
            "auc":        round(float(roc_auc_score(y_test, y_prob)) if y_test.nunique() > 1 else 0.5, 4),
            "cv_auc":     cv_auc,
            "precision":  round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
            "recall":     round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
            "f1":         round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
            "feature_importance": {
                col: round(float(imp), 4)
                for col, imp in zip(FEATURE_COLS, model.feature_importances_)
            },
        }

    joblib.dump(model, MODEL_PATH)
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)

    logger.info("Model trained. AUC=%.3f  F1=%.3f  saved to %s",
                metrics.get("auc", 0), metrics.get("f1", 0), MODEL_PATH)
    return metrics


def load_metrics() -> dict | None:
    if METRICS_PATH.exists():
        with open(METRICS_PATH) as f:
            return json.load(f)
    return None


def model_exists() -> bool:
    return MODEL_PATH.exists()


def load_model():
    if MODEL_PATH.exists():
        return joblib.load(MODEL_PATH)
    return None


if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    result = train()
    print(json.dumps(result, indent=2))
