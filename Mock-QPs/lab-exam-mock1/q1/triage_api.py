from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Healthcare Triage API")


class PatientVitals(BaseModel):
    heart_rate: int
    temperature_c: float
    oxygen_sat: int


class TriageResponse(BaseModel):
    severity_score: float
    priority: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/triage", response_model=TriageResponse)
def triage(vitals: PatientVitals):
    score = round(
        max(
            0.0,
            (vitals.heart_rate - 70) * 0.01
            + (vitals.temperature_c - 37.0) * 0.3
            + (98 - vitals.oxygen_sat) * 0.05,
        ),
        2,
    )
    priority = "URGENT" if score >= 0.5 else "STANDARD"
    return TriageResponse(severity_score=score, priority=priority)
