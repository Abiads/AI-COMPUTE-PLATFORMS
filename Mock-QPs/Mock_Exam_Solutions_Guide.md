# PGCP-AI Lab Exam — Mock Papers 1 & 2: Step-by-Step Solutions & Error Guide

> **Exam Mode:** Offline (No Internet Access). Run all commands inside your Linux/Ubuntu terminal.
> Make sure you run the pre-exam checks from `setup-guide.pdf` before starting (`python3`, `java`, `docker compose`, `git`, `curl`, and pre-pulled `nginx:alpine` and `mysql:8`).

---

## Pre-Flight Checks (Before Starting Either Mock)

```bash
# 1. Verify Git identity (prevents "Author identity unknown" errors later)
git config --global user.name "Student Name"
git config --global user.email "student@example.com"

# 2. Verify Python packages & Java
python3 -c "import pyspark, fastapi, uvicorn, pydantic; print('Python stack OK')"
java -version

# 3. Verify Docker & pre-pulled images
docker compose version
docker image ls | grep -E "nginx|mysql"
```

---

# Mock Paper 1 (`~/lab-exam-mock1`)

Create the workspace folders first:

```bash
mkdir -p ~/lab-exam-mock1/{q1,q2,q3,q4}
```

---

## Mock 1 — Q1: FastAPI Healthcare Triage Service (`~/lab-exam-mock1/q1/`)

### Step 1: Create `triage_api.py`

```bash
cd ~/lab-exam-mock1/q1
cat << 'EOF' > triage_api.py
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
EOF
```

### Step 2: Start the Server (Terminal 1)

```bash
cd ~/lab-exam-mock1/q1
uvicorn triage_api:app --host 0.0.0.0 --port 8003
```

### Step 3: Verify with `curl` (Terminal 2)

```bash
curl -s http://localhost:8003/health
echo ""
curl -s -X POST http://localhost:8003/triage \
  -H "Content-Type: application/json" \
  -d '{"heart_rate": 105, "temperature_c": 38.6, "oxygen_sat": 93}'
echo ""
```

**Expected Output:**
- `/health` → `{"status":"ok"}`
- `/triage` → `{"severity_score":1.08,"priority":"URGENT"}`

### Possible Errors & Fixes (Mock 1 Q1)
| Error | Cause | Fix |
|---|---|---|
| `ERROR: [Errno 98] Address already in use` | Port `8003` is occupied by an earlier process | Run `fuser -k 8003/tcp` or `pkill -f uvicorn`, then restart |
| `Error loading ASGI app. Could not import module "triage_api"` | Running `uvicorn` from the wrong directory | `cd ~/lab-exam-mock1/q1` before running `uvicorn` |
| `422 Unprocessable Entity` | Missing `-H "Content-Type: application/json"` or wrong JSON keys/types | Check JSON quotes and exact keys: `heart_rate`, `temperature_c`, `oxygen_sat` |
| `curl: (7) Failed to connect` | Server not running or stopped in Terminal 1 | Keep Terminal 1 open while running `curl` in Terminal 2 |

---

## Mock 1 — Q2: PySpark DataFrames & Log Analytics (`~/lab-exam-mock1/q2/`)

### Step 1: Create `logs.csv`

```bash
cd ~/lab-exam-mock1/q2
cat << 'EOF' > logs.csv
req_id,endpoint,status_code,latency_ms
1,/health,200,12
2,/predict,200,85
3,/predict,500,240
4,/metrics,200,30
5,/predict,200,95
6,/health,200,10
7,/metrics,404,15
8,/predict,200,90
EOF
```

### Step 2: Create `log_analytics.py`

```bash
cat << 'EOF' > log_analytics.py
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType, StringType, StructField, StructType

spark = (
    SparkSession.builder
    .master("local[*]")
    .appName("LogAnalytics")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

schema = StructType([
    StructField("req_id", IntegerType(), True),
    StructField("endpoint", StringType(), True),
    StructField("status_code", IntegerType(), True),
    StructField("latency_ms", IntegerType(), True),
])

df = (
    spark.read
    .option("header", True)
    .schema(schema)
    .csv("logs.csv")
)

ok_df = df.filter(F.col("status_code") == 200)

agg_df = (
    ok_df.groupBy("endpoint")
    .agg(
        F.count("*").alias("request_count"),
        F.round(F.avg("latency_ms"), 2).alias("avg_latency_ms"),
    )
    .orderBy(F.desc("request_count"))
)

print("=== Aggregated Endpoint Metrics ===")
agg_df.show()

output_path = "output/endpoint_metrics.parquet"
agg_df.write.mode("overwrite").parquet(output_path)

print("=== Read Back Parquet ===")
parquet_df = spark.read.parquet(output_path)
parquet_df.printSchema()
parquet_df.show()

spark.stop()
EOF
```

### Step 3: Run & Verify

```bash
cd ~/lab-exam-mock1/q2
python3 log_analytics.py
```

**Expected Output:**
- `/predict`: `request_count = 3`, `avg_latency_ms = 90.0`
- `/health`: `request_count = 2`, `avg_latency_ms = 11.0`
- `/metrics`: `request_count = 1`, `avg_latency_ms = 30.0`

### Possible Errors & Fixes (Mock 1 Q2)
| Error | Cause | Fix |
|---|---|---|
| `JAVA_HOME is not set` / `Java gateway process exited` | Java not found in environment | Run `export JAVA_HOME=$(dirname $(dirname $(readlink -f $(which java))))` |
| `AnalysisException: Path does not exist: file:.../logs.csv` | Running script from outside `q2/` | `cd ~/lab-exam-mock1/q2` before running `python3 log_analytics.py` |
| `AnalysisException: path .../output/endpoint_metrics.parquet already exists` | Missing `.mode("overwrite")` | Ensure `.write.mode("overwrite").parquet(...)` is used |
| Marks lost on schema | Used `inferSchema=True` | Never pass `inferSchema=True`; always pass `.schema(schema)` |

---

## Mock 1 — Q3: Local Git Workflow & Tagging (`~/lab-exam-mock1/q3/`)

### Step 1: Initialize Repo, `.gitignore`, and Initial Commit

```bash
cd ~/lab-exam-mock1/q3
git init -b main

cat << 'EOF' > .gitignore
*.csv
*.pkl
.venv/
EOF

echo "id,val" > raw_input.csv

cat << 'EOF' > features.py
WINDOW_DAYS = 7
SCALE_FACTOR = 1.0
print(f"Building features with window={WINDOW_DAYS}d")
EOF

# Verify raw_input.csv is ignored (must NOT appear in untracked files)
git status

git add .gitignore features.py
git commit -m "Initial commit: add gitignore and features.py"
```

### Step 2: Create Branches `exp-short` and `exp-long` from `main`

```bash
# Branch 1: exp-short
git checkout -b exp-short
sed -i 's/WINDOW_DAYS = 7/WINDOW_DAYS = 14/' features.py
git add features.py
git commit -m "Update WINDOW_DAYS to 14"

# Return to main before creating exp-long!
git checkout main
git checkout -b exp-long
sed -i 's/WINDOW_DAYS = 7/WINDOW_DAYS = 30/' features.py
git add features.py
git commit -m "Update WINDOW_DAYS to 30"
```

### Step 3: Merge & Trigger Conflict on `main`

```bash
git checkout main
git merge exp-short
git merge exp-long   # This will report: CONFLICT (content): Merge conflict in features.py
```

### Step 4: Resolve Conflict, Commit, Tag `v1.0`, and Show Graph

```bash
cat << 'EOF' > features.py
WINDOW_DAYS = 21
SCALE_FACTOR = 1.0
print(f"Building features with window={WINDOW_DAYS}d")
EOF

git add features.py
git commit -m "Merge exp-long into main and resolve WINDOW_DAYS=21"
git tag -a v1.0 -m "Feature pipeline v1.0"
git log --oneline --graph --decorate --all
```

### Possible Errors & Fixes (Mock 1 Q3)
| Error | Cause | Fix |
|---|---|---|
| `Author identity unknown` | Git `user.name` / `user.email` not set | Run `git config --global user.name "..."` and `git config --global user.email "..."` |
| `git merge exp-long` fast-forwards with NO conflict | Forgot `git checkout main` before `git checkout -b exp-long` | `git branch -D exp-long`, `git checkout main`, recreate `exp-long` from `main` |
| `SyntaxError` in `features.py` | Conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) left in file | Overwrite `features.py` cleanly without conflict markers |
| `git tag` has no message | Used `git tag v1.0` (lightweight) instead of `-a` | Use `git tag -a v1.0 -m "Feature pipeline v1.0"` |

---

## Mock 1 — Q4: Docker Custom Image & Bind Mounts (`~/lab-exam-mock1/q4/`)

### Step 1: Create `site/index.html` and `Dockerfile`

```bash
cd ~/lab-exam-mock1/q4
mkdir -p site

cat << 'EOF' > site/index.html
<!DOCTYPE html>
<html>
<head><title>Mock Portal</title></head>
<body><h1>Mock Portal v1</h1></body>
</html>
EOF

cat << 'EOF' > Dockerfile
FROM nginx:alpine
COPY ./site /usr/share/nginx/html
EXPOSE 80
EOF
```

### Step 2: Build Image & Run Resource-Limited Container

```bash
docker build -t mock-portal:v1 .
docker run -d --name portal-app -p 8086:80 --cpus 1.0 --memory 256m mock-portal:v1

curl -s http://localhost:8086
docker stats --no-stream portal-app
```

### Step 3: Run Bind-Mounted Container & Verify Live Update

```bash
docker run -d --name portal-live -p 8087:80 -v "$(pwd)/site:/usr/share/nginx/html" nginx:alpine

# Update index.html without rebuilding
sed -i 's/Mock Portal v1/Mock Portal v2/' site/index.html

curl -s http://localhost:8087
```

### Possible Errors & Fixes (Mock 1 Q4)
| Error | Cause | Fix |
|---|---|---|
| `permission denied while trying to connect to Docker daemon` | User not in `docker` group | Run `sudo usermod -aG docker $USER && newgrp docker` |
| `Conflict. The container name "/portal-app" is already in use` | Previous container still exists | Run `docker rm -f portal-app portal-live` |
| `Bind for 0.0.0.0:8086 failed: port is already allocated` | Port already bound by another container | Stop/remove the conflicting container (`docker ps`) |
| `invalid reference format` or volume not updating | Relative path in `-v` (e.g., `./site:...`) | Always use `"$(pwd)/site:/usr/share/nginx/html"` |
| `docker build` tries to contact Docker Hub offline | `nginx:alpine` not cached or pull attempted | Confirm `docker image ls` shows `nginx:alpine`; add `--pull=false` |

---
---

# Mock Paper 2 (`~/lab-exam-mock2`)

Create the workspace folders first:

```bash
mkdir -p ~/lab-exam-mock2/{q1,q2,q3,q4}
```

---

## Mock 2 — Q1: PySpark SQL & Multi-Table Join (`~/lab-exam-mock2/q1/`)

### Step 1: Create `products.csv` and `sales.csv`

```bash
cd ~/lab-exam-mock2/q1

cat << 'EOF' > products.csv
product_id,product_name,category,unit_price
P1,Laptop,Electronics,900.00
P2,Mouse,Electronics,25.00
P3,Desk Chair,Furniture,180.00
P4,Notebook,Stationery,5.00
P5,Monitor,Electronics,300.00
EOF

cat << 'EOF' > sales.csv
sale_id,product_id,quantity
S101,P1,2
S102,P2,5
S103,P3,3
S104,P1,1
S105,P4,10
S106,P5,2
S107,P2,4
EOF
```

### Step 2: Create `sales_join.py`

```bash
cat << 'EOF' > sales_join.py
from pyspark.sql import SparkSession
from pyspark.sql.types import DoubleType, IntegerType, StringType, StructField, StructType

spark = (
    SparkSession.builder
    .master("local[*]")
    .appName("SalesJoinSQL")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

products_schema = StructType([
    StructField("product_id", StringType(), True),
    StructField("product_name", StringType(), True),
    StructField("category", StringType(), True),
    StructField("unit_price", DoubleType(), True),
])

sales_schema = StructType([
    StructField("sale_id", StringType(), True),
    StructField("product_id", StringType(), True),
    StructField("quantity", IntegerType(), True),
])

products_df = spark.read.option("header", True).schema(products_schema).csv("products.csv")
sales_df = spark.read.option("header", True).schema(sales_schema).csv("sales.csv")

products_df.createOrReplaceTempView("products")
sales_df.createOrReplaceTempView("sales")

summary_df = spark.sql("""
    SELECT
        p.category,
        SUM(s.quantity) AS total_units,
        ROUND(SUM(s.quantity * p.unit_price), 2) AS total_revenue
    FROM sales s
    JOIN products p ON s.product_id = p.product_id
    GROUP BY p.category
""")

print("=== Category Sales Summary ===")
summary_df.show()

output_path = "output/sales_report.parquet"
summary_df.write.mode("overwrite").parquet(output_path)

print("=== Read Back Parquet ===")
read_df = spark.read.parquet(output_path)
read_df.printSchema()
read_df.show()

spark.stop()
EOF
```

### Step 3: Run & Verify

```bash
cd ~/lab-exam-mock2/q1
python3 sales_join.py
```

**Expected Output:**
- `Electronics`: `total_units = 14`, `total_revenue = 3525.0` (`3*900 + 9*25 + 2*300`)
- `Furniture`: `total_units = 3`, `total_revenue = 540.0`
- `Stationery`: `total_units = 10`, `total_revenue = 50.0`

### Possible Errors & Fixes (Mock 2 Q1)
| Error | Cause | Fix |
|---|---|---|
| `Table or view not found: products` | Forgot `createOrReplaceTempView` or typo in view name | Ensure both `products` and `sales` views are registered before `spark.sql(...)` |
| `total_revenue` is `null` | `unit_price` read as wrong type or CSV has extra spaces | Verify `DoubleType()` in `products_schema` and clean CSV lines |
| `JAVA_HOME` / `Path does not exist` | Same as Mock 1 Q2 | Set `JAVA_HOME` and run from inside `~/lab-exam-mock2/q1` |

---

## Mock 2 — Q2: Docker Compose Multi-Service Stack (`~/lab-exam-mock2/q2/`)

### Step 1: Create `compose.yaml`

```bash
cd ~/lab-exam-mock2/q2
cat << 'EOF' > compose.yaml
services:
  db:
    image: mysql:8
    container_name: mock-mysql
    environment:
      MYSQL_ROOT_PASSWORD: "MockPass#123"
      MYSQL_DATABASE: "mockdb"
    volumes:
      - mock_db_vol:/var/lib/mysql
    networks:
      - mock-net

  web:
    image: nginx:alpine
    container_name: mock-web
    ports:
      - "8088:80"
    depends_on:
      - db
    networks:
      - mock-net

volumes:
  mock_db_vol: {}

networks:
  mock-net:
    driver: bridge
EOF
```

### Step 2: Start Stack & Wait for MySQL Readiness

```bash
docker compose up -d
docker compose ps
# Wait ~15-20s for MySQL first-time initialization
sleep 20
```

### Step 3: Connect to `mock-mysql`, Create Table, Insert & Query

```bash
docker exec -it mock-mysql mysql -u root -pMockPass#123 mockdb
```

Inside the `mysql>` prompt:
```sql
CREATE TABLE courses (id INT PRIMARY KEY, title VARCHAR(50));
INSERT INTO courses VALUES (1, 'Spark'), (2, 'Kubernetes');
SELECT * FROM courses;
EXIT;
```

### Step 4: Test Persistence Across `down` / `up` (WITHOUT `-v`)

```bash
docker compose down
docker compose up -d
sleep 10

docker exec -it mock-mysql mysql -u root -pMockPass#123 mockdb -e "SELECT * FROM courses;"
curl -I http://localhost:8088
```

### Possible Errors & Fixes (Mock 2 Q2)
| Error | Cause | Fix |
|---|---|---|
| `ERROR 2002 (HY000): Can't connect to local MySQL server through socket` | MySQL is still initializing on first startup | Wait 15–20 seconds (`docker logs mock-mysql` until `ready for connections`) and retry |
| Table `courses` disappears after restart | Ran `docker compose down -v` | **Never** pass `-v`! `-v` deletes `mock_db_vol` |
| `ERROR 1045 (28000): Access denied` | Password mismatch or space after `-p` | Use `-pMockPass#123` with **no space** between `-p` and password |
| `yaml: line ... did not find expected key` | Tabs or uneven indentation in `compose.yaml` | Use 2-space indentation only |
| `port 8088 already allocated` | Old container still running | `docker rm -f mock-web mock-mysql` |

---

## Mock 2 — Q3: FastAPI Single & Batch Inference (`~/lab-exam-mock2/q3/`)

### Step 1: Create `serve.py`

```bash
cd ~/lab-exam-mock2/q3
cat << 'EOF' > serve.py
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
EOF
```

### Step 2: Start Server (Terminal 1)

```bash
cd ~/lab-exam-mock2/q3
uvicorn serve:app --host 0.0.0.0 --port 8001
```

### Step 3: Verify All 3 Endpoints with `curl` (Terminal 2)

```bash
curl -s http://localhost:8001/health
echo ""
curl -s -X POST http://localhost:8001/predict \
  -H "Content-Type: application/json" \
  -d '{"feature_a": 70.0, "feature_b": 40.0}'
echo ""
curl -s -X POST http://localhost:8001/predict/batch \
  -H "Content-Type: application/json" \
  -d '[{"feature_a": 70.0, "feature_b": 40.0}, {"feature_a": 20.0, "feature_b": 30.0}]'
echo ""
```

**Expected Output:**
- `/health` → `{"status":"healthy"}`
- `/predict` → `{"prediction":58.0,"category":"POSITIVE"}`
- `/predict/batch` → `[{"prediction":58.0,"category":"POSITIVE"},{"prediction":24.0,"category":"NEGATIVE"}]`

### Possible Errors & Fixes (Mock 2 Q3)
| Error | Cause | Fix |
|---|---|---|
| `TypeError: 'type' object is not subscriptable` | Python < 3.9 with `list[ItemRequest]` | Use `from typing import List` and `List[ItemRequest]` if on Python 3.8 |
| Port `8001` in use | Another process on `8001` | Run `fuser -k 8001/tcp` and restart `uvicorn` |
| Wrong `/health` string | Confusing Mock 1 (`"ok"`) with Mock 2 (`"healthy"`) | Double-check `"healthy"` for Mock 2 |

---

## Mock 2 — Q4: Local Git Workflow, Tagging & Conflict Resolution (`~/lab-exam-mock2/q4/`)

### Step 1: Initialize Repo, `.gitignore`, and Initial Commit

```bash
cd ~/lab-exam-mock2/q4
git init -b main

cat << 'EOF' > .gitignore
*.parquet
*.log
__pycache__/
EOF

echo "starting run" > run.log

cat << 'EOF' > config.py
BATCH_SIZE = 32
MODEL_NAME = "churn-v1"
EOF

git status   # Confirm run.log does NOT appear
git add .gitignore config.py
git commit -m "Initial commit: add gitignore and config.py"
```

### Step 2: Create `feat-1` and `feat-2` from `main`

```bash
git checkout -b feat-1
sed -i 's/BATCH_SIZE = 32/BATCH_SIZE = 64/' config.py
git add config.py
git commit -m "Set BATCH_SIZE to 64"

git checkout main
git checkout -b feat-2
sed -i 's/BATCH_SIZE = 32/BATCH_SIZE = 128/' config.py
git add config.py
git commit -m "Set BATCH_SIZE to 128"
```

### Step 3: Merge, Resolve Conflict, Tag `v1.0`, and View Graph

```bash
git checkout main
git merge feat-1
git merge feat-2   # Triggers CONFLICT in config.py

cat << 'EOF' > config.py
BATCH_SIZE = 96
MODEL_NAME = "churn-v1"
EOF

git add config.py
git commit -m "Merge feat-2 and resolve BATCH_SIZE=96"
git tag -a v1.0 -m "Release v1.0"
git log --oneline --graph --decorate --all
```

### Possible Errors & Fixes (Mock 2 Q4)
| Error | Cause | Fix |
|---|---|---|
| No merge conflict on `git merge feat-2` | Created `feat-2` while still on `feat-1` | Always `git checkout main` before `git checkout -b feat-2` |
| `run.log` appears in `git status` | Typo in `.gitignore` or `run.log` already staged | Ensure `*.log` is in `.gitignore`; if staged, run `git rm --cached run.log` |
| `error: tag 'v1.0' already exists` | Re-running tag command | Delete old tag with `git tag -d v1.0` then re-run `git tag -a v1.0 -m "Release v1.0"` |
