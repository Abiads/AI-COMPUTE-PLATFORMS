from datetime import datetime, timezone
import json
import os
import time
import urllib.request

from kafka import KafkaConsumer, KafkaProducer
from pyspark.ml import Pipeline
from pyspark.ml.classification import LogisticRegression, RandomForestClassifier
from pyspark.ml.evaluation import (
    BinaryClassificationEvaluator,
    MulticlassClassificationEvaluator,
)
from pyspark.ml.feature import (
    Imputer,
    OneHotEncoder,
    StandardScaler,
    StringIndexer,
    VectorAssembler,
)
from pyspark.sql import SparkSession

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
MODELS_DIR = os.getenv("MODELS_DIR", "/models")
SPARK_CORES = os.getenv("SPARK_LOCAL_CORES", "1")
SPARK_MEM = os.getenv("SPARK_DRIVER_MEMORY", "512m")


def emit_status(producer: KafkaProducer, job_id: str, status: str, progress: int, message: str, metrics=None):
    payload = {
        "job_id": job_id,
        "status": status,
        "progress": progress,
        "message": message,
        "metrics": metrics,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    producer.send("training-status", value=payload).get(timeout=10)


def build_pipeline(algorithm: str, target_col: str) -> Pipeline:
    imputer = Imputer(
        inputCols=["tenure_months", "monthly_charges", "total_charges", "support_tickets"],
        outputCols=["tenure_imp", "monthly_imp", "total_imp", "tickets_imp"],
        strategy="median",
    )
    c_idx = StringIndexer(inputCol="contract_type", outputCol="contract_idx", handleInvalid="keep")
    p_idx = StringIndexer(inputCol="payment_method", outputCol="payment_idx", handleInvalid="keep")
    ohe = OneHotEncoder(
        inputCols=["contract_idx", "payment_idx"],
        outputCols=["contract_vec", "payment_vec"],
    )
    assembler = VectorAssembler(
        inputCols=["tenure_imp", "monthly_imp", "total_imp", "tickets_imp", "contract_vec", "payment_vec"],
        outputCol="raw_features",
        handleInvalid="skip",
    )
    scaler = StandardScaler(inputCol="raw_features", outputCol="features", withStd=True, withMean=False)
    clf = (
        LogisticRegression(featuresCol="features", labelCol=target_col, maxIter=20)
        if algorithm == "logistic_regression"
        else RandomForestClassifier(featuresCol="features", labelCol=target_col, numTrees=20, maxDepth=5, seed=42)
    )
    return Pipeline(stages=[imputer, c_idx, p_idx, ohe, assembler, scaler, clf])


def run_job(spark: SparkSession, producer: KafkaProducer, job: dict):
    job_id = job["job_id"]
    t0 = time.time()
    try:
        emit_status(producer, job_id, "LOADING", 15, f"Reading dataset from {job['dataset_location']}...")
        path = job["dataset_location"]
        if path.startswith(("http://", "https://")):
            local_csv = f"/tmp/{job_id}.csv"
            urllib.request.urlretrieve(path, local_csv)
            path = local_csv

        df = spark.read.csv(path, header=True, inferSchema=True)

        emit_status(producer, job_id, "PREPROCESSING", 35, "Imputing nulls, encoding categoricals, scaling features...")
        target_col = job.get("target_column", "churned")
        df = df.dropna(subset=[target_col])

        emit_status(producer, job_id, "TRAINING", 65, f"Fitting {job.get('algorithm', 'random_forest')} pipeline...")
        split = float(job.get("test_split", 0.2))
        train_df, test_df = df.randomSplit([1.0 - split, split], seed=42)
        pipeline = build_pipeline(job.get("algorithm", "random_forest"), target_col)
        model = pipeline.fit(train_df)

        emit_status(producer, job_id, "EVALUATING", 85, "Evaluating AUC-ROC, Accuracy, and F1 on test split...")
        preds = model.transform(test_df)
        auc = BinaryClassificationEvaluator(labelCol=target_col, metricName="areaUnderROC").evaluate(preds)
        acc = MulticlassClassificationEvaluator(labelCol=target_col, metricName="accuracy").evaluate(preds)
        f1 = MulticlassClassificationEvaluator(labelCol=target_col, metricName="f1").evaluate(preds)

        model_out = os.path.join(MODELS_DIR, job_id)
        model.write().overwrite().save(model_out)

        metrics = {
            "accuracy": round(acc, 4),
            "f1_score": round(f1, 4),
            "auc_roc": round(auc, 4),
            "train_rows": train_df.count(),
            "test_rows": test_df.count(),
            "duration_sec": round(time.time() - t0, 2),
        }
        with open(os.path.join(model_out, "metadata.json"), "w", encoding="utf-8") as f:
            json.dump({"job_id": job_id, "algorithm": job.get("algorithm"), "metrics": metrics}, f, indent=2)

        emit_status(producer, job_id, "COMPLETED", 100, f"Model saved to {model_out}", metrics=metrics)
    except Exception as exc:
        emit_status(producer, job_id, "FAILED", 100, f"Job failed: {exc}")


def main():
    spark = (
        SparkSession.builder
        .master(f"local[{SPARK_CORES}]")
        .appName("SmartChurn_Spark_Trainer")
        .config("spark.driver.memory", SPARK_MEM)
        .config("spark.sql.shuffle.partitions", "3")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP.split(","),
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )
    consumer = KafkaConsumer(
        "training-jobs",
        bootstrap_servers=KAFKA_BOOTSTRAP.split(","),
        group_id="smartchurn-trainer-group",
        auto_offset_reset="earliest",
        value_deserializer=lambda b: json.loads(b.decode("utf-8")),
    )

    print("SmartChurn Spark Trainer listening on topic 'training-jobs'...")
    for msg in consumer:
        run_job(spark, producer, msg.value)


if __name__ == "__main__":
    main()
