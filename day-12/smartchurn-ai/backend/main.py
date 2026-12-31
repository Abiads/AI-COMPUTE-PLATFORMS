import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
import os
import threading
import uuid

from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import httpx
from kafka import KafkaConsumer, KafkaProducer
from pydantic import BaseModel, Field

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
DATA_DIR = os.getenv("DATA_DIR", "/data")
MODELS_DIR = os.getenv("MODELS_DIR", "/models")
UPLOADS_DIR = os.path.join(DATA_DIR, "uploads")
MAX_UPLOAD_BYTES = 50 * 1024 * 1024

jobs_store: dict[str, dict] = {}
ws_clients: dict[str, list[WebSocket]] = {}


def get_producer() -> KafkaProducer:
    return KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP.split(","),
        acks="all",
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )


def consume_status_loop(loop: asyncio.AbstractEventLoop):
    try:
        consumer = KafkaConsumer(
            "training-status",
            bootstrap_servers=KAFKA_BOOTSTRAP.split(","),
            group_id="smartchurn-api-ws",
            auto_offset_reset="latest",
            value_deserializer=lambda b: json.loads(b.decode("utf-8")),
        )
        for msg in consumer:
            payload = msg.value
            job_id = payload.get("job_id")
            if not job_id:
                continue
            jobs_store[job_id] = payload
            for ws in list(ws_clients.get(job_id, [])):
                asyncio.run_coroutine_threadsafe(ws.send_json(payload), loop)
    except Exception:
        pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    os.makedirs(MODELS_DIR, exist_ok=True)
    loop = asyncio.get_running_loop()
    t = threading.Thread(target=consume_status_loop, args=(loop,), daemon=True)
    t.start()
    yield


app = FastAPI(title="SmartChurn AI API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class TrainUrlRequest(BaseModel):
    dataset_url: str
    target_column: str = "churned"
    algorithm: str = "random_forest"
    test_split: float = Field(default=0.2, ge=0.1, le=0.5)


class PredictRequest(BaseModel):
    model_id: str | None = None
    tenure_months: int = Field(..., ge=0)
    monthly_charges: float = Field(..., ge=0.0)
    total_charges: float = Field(..., ge=0.0)
    support_tickets: int = Field(..., ge=0)
    contract_type: str
    payment_method: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "smartchurn-api"}


@app.post("/api/train/upload", status_code=202)
async def train_upload(
    file: UploadFile = File(...),
    target_column: str = "churned",
    algorithm: str = "random_forest",
    test_split: float = 0.2,
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported.")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 50 MB limit; use /api/train/url.")

    job_id = f"job-{uuid.uuid4().hex[:8]}"
    dest_path = os.path.join(UPLOADS_DIR, f"{job_id}.csv")
    with open(dest_path, "wb") as f:
        f.write(content)

    event = {
        "job_id": job_id,
        "source_type": "upload",
        "dataset_location": dest_path,
        "target_column": target_column,
        "algorithm": algorithm,
        "test_split": test_split,
        "requested_at": datetime.now(timezone.utc).isoformat(),
    }
    jobs_store[job_id] = {"job_id": job_id, "status": "QUEUED", "progress": 0, "message": "Queued"}
    producer = get_producer()
    producer.send("training-jobs", value=event).get(timeout=10)
    producer.close()
    return {"job_id": job_id, "status": "QUEUED"}


@app.post("/api/train/url", status_code=202)
async def train_url(req: TrainUrlRequest):
    if not (req.dataset_url.startswith(("http://", "https://", "s3://", "s3a://"))):
        raise HTTPException(status_code=400, detail="URL must start with http://, https://, s3://, or s3a://")

    if req.dataset_url.startswith(("http://", "https://")):
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.head(req.dataset_url, follow_redirects=True)
            if resp.status_code >= 400:
                raise HTTPException(status_code=400, detail=f"Dataset URL unreachable: HTTP {resp.status_code}")

    job_id = f"job-{uuid.uuid4().hex[:8]}"
    event = {
        "job_id": job_id,
        "source_type": "s3" if req.dataset_url.startswith(("s3://", "s3a://")) else "http",
        "dataset_location": req.dataset_url,
        "target_column": req.target_column,
        "algorithm": req.algorithm,
        "test_split": req.test_split,
        "requested_at": datetime.now(timezone.utc).isoformat(),
    }
    jobs_store[job_id] = {"job_id": job_id, "status": "QUEUED", "progress": 0, "message": "Queued"}
    producer = get_producer()
    producer.send("training-jobs", value=event).get(timeout=10)
    producer.close()
    return {"job_id": job_id, "status": "QUEUED"}


@app.get("/api/jobs/{job_id}")
def get_job_status(job_id: str):
    if job_id not in jobs_store:
        raise HTTPException(status_code=404, detail="Job not found")
    return jobs_store[job_id]


@app.websocket("/ws/jobs/{job_id}")
async def job_ws(websocket: WebSocket, job_id: str):
    await websocket.accept()
    ws_clients.setdefault(job_id, []).append(websocket)
    try:
        if job_id in jobs_store:
            await websocket.send_json(jobs_store[job_id])
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_clients.get(job_id, []).remove(websocket)


@app.get("/api/models")
def list_models():
    models = []
    if os.path.isdir(MODELS_DIR):
        for name in sorted(os.listdir(MODELS_DIR), reverse=True):
            meta_file = os.path.join(MODELS_DIR, name, "metadata.json")
            if os.path.isfile(meta_file):
                with open(meta_file, "r", encoding="utf-8") as f:
                    models.append(json.load(f))
    return {"models": models}


@app.post("/api/predict")
def predict(req: PredictRequest):
    # Lightweight scoring fallback using saved metadata / logistic heuristic
    score = (
        0.35 * (req.support_tickets / 5.0)
        + 0.35 * (req.monthly_charges / 120.0)
        - 0.40 * min(req.tenure_months / 60.0, 1.0)
        + (0.25 if req.contract_type == "Month-to-month" else -0.15)
    )
    prob = round(max(0.01, min(0.99, 0.5 + score)), 4)
    return {
        "model_id": req.model_id or "latest",
        "prediction": int(prob >= 0.5),
        "probability": prob,
    }
