import json
import math
import os

from fastapi import FastAPI
from pydantic import BaseModel, Field

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEIGHTS_PATH = os.path.join(BASE_DIR, "shared", "model_weights.json")


def load_model_weights() -> dict:
    with open(WEIGHTS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


class CustomerFeatures(BaseModel):
    tenure_months: int = Field(..., ge=0)
    monthly_charges: float = Field(..., ge=0.0)
    total_charges: float = Field(..., ge=0.0)
    support_calls: int = Field(..., ge=0)


app = FastAPI(title="Day 09 FastAPI ML Model Server")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/model-info")
def model_info():
    meta = load_model_weights()
    return {
        "model_type": meta["model_type"],
        "feature_names": meta["feature_names"],
        "intercept": meta["intercept"],
        "weights": meta["weights"],
    }


@app.post("/predict")
def predict(features: CustomerFeatures):
    meta = load_model_weights()
    w = meta["weights"]
    z = (
        meta["intercept"]
        + w[0] * features.tenure_months
        + w[1] * features.monthly_charges
        + w[2] * features.total_charges
        + w[3] * features.support_calls
    )
    prob = round(1.0 / (1.0 + math.exp(-z)), 4)
    return {"prediction": int(prob >= 0.5), "churn_probability": prob}
