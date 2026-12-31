# SmartChurn AI — Day 12 Capstone Solution

Low-config, event-driven distributed ML platform implementing [CAPSTONE_PROJECT.pdf](../CAPSTONE_PROJECT.pdf):
- **ReactJS + Nginx (`frontend/`):** 3-screen UI (Dataset & Training Config, Live WebSocket Monitor, Prediction Tester & Model Registry) on port `3000`.
- **FastAPI + Uvicorn (`backend/`):** 7 REST/WebSocket endpoints (`/api/train/upload`, `/api/train/url`, `/ws/jobs/{job_id}`, `/api/jobs/{job_id}`, `/api/models`, `/api/predict`, `/health`) on port `8000`.
- **Apache Kafka (`kafka`):** Single-broker KRaft (`-Xms256m -Xmx256m`) carrying `training-jobs` and `training-status`.
- **PySpark MLlib (`spark-trainer/`):** Consumes `training-jobs`, runs `Imputer` → `StringIndexer` → `OneHotEncoder` → `VectorAssembler` → `StandardScaler` → `RandomForestClassifier` / `LogisticRegression` (`local[1]`, `512m`), and saves `PipelineModel` + `metadata.json`.
- **CI/CD (`Jenkinsfile`):** Multi-agent Declarative Pipeline (`nodejs` + `python-pip` parallel CI, Docker build/push, staging smoke test, `main` manual approval).

## Run Locally
```bash
cd day-12/smartchurn-ai
docker compose up -d --build
# UI: http://localhost:3000 | API Docs: http://localhost:8000/docs
```
