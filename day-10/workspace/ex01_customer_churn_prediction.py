import os

from pyspark.ml import Pipeline, PipelineModel
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.evaluation import (
    BinaryClassificationEvaluator,
    MulticlassClassificationEvaluator,
)
from pyspark.ml.feature import (
    OneHotEncoder,
    StandardScaler,
    StringIndexer,
    VectorAssembler,
)
from pyspark.sql import SparkSession


# Step 1: Start SparkSession
# - shuffle.partitions=3 speeds up small datasets on 1-core workers (default is 200)
# - maxToStringFields=100 prevents Spark from warning when printing wide logical plans
spark = (
    SparkSession.builder
    .appName("Ex1 - Customer Churn Prediction Pipeline")
    .config("spark.sql.shuffle.partitions", "3")
    .config("spark.sql.debug.maxToStringFields", "100")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")  # Hide verbose INFO logs; show only WARN/ERROR

# Resolve paths relative to this script so it works in Docker (/opt/spark-app) & locally
base_dir = os.path.dirname(os.path.abspath(__file__))
data_path = os.path.join(base_dir, "data", "telecom_churn.csv")
model_path = os.path.join(base_dir, "models", "churn_pipeline")

# Step 2: Load the CSV dataset with column headers and automatic data-type inference
df = spark.read.csv(data_path, header=True, inferSchema=True)
print("Schema:")
df.printSchema()

# Step 3: Split raw data first (80% train, 20% test) with fixed seed=42 for reproducibility
# Splitting BEFORE fitting indexers/scalers prevents test data leakage into training stats
train_df, test_df = df.randomSplit([0.8, 0.2], seed=42)
print(f"Train rows: {train_df.count()} | Test rows: {test_df.count()}")

# Step 4: Define all Pipeline stages (each stage transforms the DataFrame for the next)
# 4a. StringIndexer: maps text categories (e.g. "Month-to-Month") -> numeric indices (0.0, 1.0, ...)
#     handleInvalid="keep" safely assigns unseen labels at inference time to an extra bucket
contract_indexer = StringIndexer(
    inputCol="contract_type", outputCol="contract_idx", handleInvalid="keep"
)
internet_indexer = StringIndexer(
    inputCol="internet_service", outputCol="internet_idx", handleInvalid="keep"
)

# 4b. OneHotEncoder: converts category indices -> binary vectors so linear models don't assume 0 < 1 < 2
ohe = OneHotEncoder(
    inputCols=["contract_idx", "internet_idx"],
    outputCols=["contract_vec", "internet_vec"],
)

# 4c. VectorAssembler: combines all numeric + OHE columns into a single vector column ("raw_features")
#     handleInvalid="skip" drops any row with null/NaN in feature columns
assembler = VectorAssembler(
    inputCols=[
        "tenure_months",
        "monthly_charges",
        "total_charges",
        "support_calls",
        "contract_vec",
        "internet_vec",
    ],
    outputCol="raw_features",
    handleInvalid="skip",
)

# 4d. StandardScaler: scales features by standard deviation (withStd=True)
#     withMean=False keeps OHE sparse vectors sparse (avoids converting zeros into dense numbers)
scaler = StandardScaler(
    inputCol="raw_features", outputCol="features", withStd=True, withMean=False
)

# 4e. LogisticRegression: binary classifier predicting "churn" (0 or 1) from "features"
lr = LogisticRegression(featuresCol="features", labelCol="churn", maxIter=20)

# Chain all 6 stages into one Pipeline so preprocessing + model stay coupled together
pl = Pipeline(stages=[contract_indexer, internet_indexer, ohe, assembler, scaler, lr])

# Step 5: Fit the entire Pipeline on train_df (learns index mappings, std-devs, and LR weights)
pl_model = pl.fit(train_df)

# Step 6: Export / save the trained PipelineModel to disk (overwrite replaces any older version)
pl_model.write().overwrite().save(model_path)
print(f"Saved PipelineModel to: {model_path}")

# Step 7: Load the saved PipelineModel back from disk and run inference on raw test_df
# transform() automatically applies StringIndexer -> OHE -> Assembler -> Scaler -> LogisticRegression
loaded_model = PipelineModel.load(model_path)
predictions = loaded_model.transform(test_df)

print("=== Test Predictions (from loaded PipelineModel) ===")
# probability = [P(churn=0), P(churn=1)], prediction = final predicted class (0.0 or 1.0)
predictions.select(
    "customer_id", "tenure_months", "support_calls", "contract_type", "churn", "prediction", "probability"
).show(truncate=False)

# Step 8: Evaluate model performance on test_df
# - BinaryClassificationEvaluator(metricName="areaUnderROC"):
#   Uses the model's `rawPrediction` scores against true `churn` (0/1) to compute AUC-ROC (0.5=random, 1.0=perfect).
auc_eval = BinaryClassificationEvaluator(labelCol="churn", metricName="areaUnderROC")

# - MulticlassClassificationEvaluator(metricName="accuracy"):
#   Compares hard `prediction` (0.0/1.0) vs true `churn` and returns fraction of correct predictions (correct / total).
acc_eval = MulticlassClassificationEvaluator(
    labelCol="churn", predictionCol="prediction", metricName="accuracy"
)

# .evaluate(predictions) runs the metric calculation on the transformed test DataFrame
print("Test AUC-ROC :", round(auc_eval.evaluate(predictions), 4))
print("Test Accuracy:", round(acc_eval.evaluate(predictions), 4))

# Release SparkSession and executor resources cleanly
spark.stop()
