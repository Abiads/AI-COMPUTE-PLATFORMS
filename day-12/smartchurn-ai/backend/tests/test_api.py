from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_predict():
    resp = client.post(
        "/api/predict",
        json={
            "tenure_months": 3,
            "monthly_charges": 95.0,
            "total_charges": 285.0,
            "support_tickets": 4,
            "contract_type": "Month-to-month",
            "payment_method": "Electronic check",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["prediction"] in (0, 1)
    assert 0.0 <= data["probability"] <= 1.0
