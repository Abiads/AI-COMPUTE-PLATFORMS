# Day 09 Assignment Report — Spark MLlib & FastAPI Serving

## Deliverables ([day-9/Assignment/solutions/](.))
- **Q1 — [q1_decision_tree_pipeline.py](q1_decision_tree_pipeline.py):** Builds a Spark MLlib `Pipeline` (`StringIndexer`, `VectorAssembler`, `DecisionTreeClassifier`) on `data/customers.csv`, evaluates on an `80/20` split, and prints predictions + confusion counts + accuracy.
- **Q2 — [q2_tuned_tree.py](q2_tuned_tree.py):** Extends Q1 with `ParamGridBuilder` (`maxDepth` `[2, 4]`) and `CrossValidator(numFolds=2)`, printing the best `maxDepth` and tuned accuracy.
- **Q3 — [q3_batch_scoring.py](q3_batch_scoring.py):** Defines `@F.pandas_udf("double")` (`compute_risk_score`) and scores `data/customers.csv` across Spark.
- **Q4 — [ex05_fastapi_model_server.py](ex05_fastapi_model_server.py):** Adds `GET /model-info` returning `model_type`, `feature_names`, `intercept`, and `weights` loaded from [shared/model_weights.json](shared/model_weights.json), plus `POST /predict` and `GET /health`.

## How to Run
```powershell
# Q1-Q3 via Spark (WSL / Docker)
spark-submit q1_decision_tree_pipeline.py
spark-submit q2_tuned_tree.py
spark-submit q3_batch_scoring.py

# Q4 via Day 9 minimal FastAPI venv
..\Examples\.venv\Scripts\uvicorn.exe ex05_fastapi_model_server:app --app-dir . --port 8000
# Test: http://127.0.0.1:8000/model-info and http://127.0.0.1:8000/docs
```
