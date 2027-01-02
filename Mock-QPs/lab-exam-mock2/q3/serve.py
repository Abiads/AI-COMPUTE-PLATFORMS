from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Single & Batch Inference API")


class ItemRequest(BaseModel):
    feature_a: float
    feature_b: float


class ItemResponse(BaseModel):
    prediction: float
    category: str


def score_item(item: ItemRequest) -> ItemResponse:
    pred = round(0.6 * item.feature_a + 0.4 * item.feature_b, 2)
    cat = "POSITIVE" if pred >= 50.0 else "NEGATIVE"
    return ItemResponse(prediction=pred, category=cat)


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/predict", response_model=ItemResponse)
def predict(item: ItemRequest):
    return score_item(item)


@app.post("/predict/batch", response_model=list[ItemResponse])
def predict_batch(items: list[ItemRequest]):
    return [score_item(item) for item in items]
