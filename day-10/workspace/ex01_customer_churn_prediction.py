"""
Demo on machine learning using Spark's MLlib.
Customer churn prediction.
"""

import os
from pyspark.sql import SparkSession, functions as F
from pyspark.ml import Pipeline
from pyspark.ml.feature import StringIndexer, OneHotEncoder, VectorAssembler, StandardScaler
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.evaluation import BinaryClassificationEvaluator, MulticlassClassificationEvaluator

spark = (
    SparkSession
    .builder
    .appName("Ex1-Customer Chrun Prediction")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

# Load the dataset
data_path = os.path.join(os.path.dirname(__file__), "data", "telecom_churn.csv")
df = spark.read.csv(data_path, header=True, inferSchema=True)
print(f"Total rows = {df.count()}")
df.printSchema()

# Split the data into training (80%) and test (20%) sets
train_df, test_df = df.randomSplit([0.8, 0.2], 42)
print(f"Training rows: {train_df.count()}, testing rows: {test_df.count()}")

# Define feature engineering + model pipeline stages
contract_idx = StringIndexer(inputCol="contract_type", outputCol="contract_idx", handleInvalid="keep")
internet_idx = StringIndexer(inputCol="internet_service", outputCol="internet_idx", handleInvalid="keep")

encoder = OneHotEncoder(
    inputCols=["contract_idx", "internet_idx"],
    outputCols=["contract_vec", "internet_vec"]
)

assembler = VectorAssembler(
    inputCols=[
        "tenure_months",
        "monthly_charges",
        "total_charges",
        "support_calls",
        "contract_vec",
        "internet_vec"
    ],
    outputCol="raw_features"
)

scaler = StandardScaler(
    inputCol="raw_features",
    outputCol="features",
    withMean=True,
    withStd=True
)

lr = LogisticRegression(
    featuresCol="features",
    labelCol="churn",
    maxIter=20,
    regParam=0.01
)

pl = Pipeline(
    stages=[
        contract_idx,
        internet_idx,
        encoder,
        assembler,
        scaler,
        lr
    ]
)

# Fit the pipeline
# all. estimators learn from the train_df only
model = pl.fit(train_df)

# generate predictions on the test_df
predictions = model.transform(test_df)

roc_eval = BinaryClassificationEvaluator(labelCol="churn", metricName="areaUnderROC")
acc_eval = MulticlassClassificationEvaluator(labelCol="churn", metricName="accuracy", predictionCol="prediction")

print(f"Test area under ROC = {roc_eval.evaluate(predictions)}")
print(f"Test accuracy = {acc_eval.evaluate(predictions)}")

# inspect the sample predictions
predictions.select(
    "customer_id",
    "contract_type",
    "tenure_months",
    "support_calls",
    "churn",
    F.col("prediction").cast("int").alias("predicted_churn")
).show(truncate=False)

spark.stop()