import os

from pyspark.ml import Pipeline
from pyspark.ml.classification import DecisionTreeClassifier
from pyspark.ml.evaluation import MulticlassClassificationEvaluator
from pyspark.ml.feature import StringIndexer, VectorAssembler
from pyspark.sql import SparkSession


def main():
    spark = (
        SparkSession.builder
        .appName("Day09_Q1_DecisionTree_Pipeline")
        .config("spark.sql.shuffle.partitions", "3")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "data", "customers.csv")
    df = spark.read.csv(data_path, header=True, inferSchema=True)

    indexer = StringIndexer(
        inputCol="contract_type", outputCol="contract_idx", handleInvalid="keep"
    )
    assembler = VectorAssembler(
        inputCols=[
            "tenure_months",
            "monthly_charges",
            "total_charges",
            "support_calls",
            "contract_idx",
        ],
        outputCol="features",
        handleInvalid="skip",
    )
    dt = DecisionTreeClassifier(featuresCol="features", labelCol="churn", seed=42)

    pipeline = Pipeline(stages=[indexer, assembler, dt])

    train_df, test_df = df.randomSplit([0.8, 0.2], seed=42)
    model = pipeline.fit(train_df)
    predictions = model.transform(test_df)

    print("=== Test Predictions & Confusion Table ===")
    predictions.select(
        "customer_id", "contract_type", "churn", "prediction", "probability"
    ).show(truncate=False)

    predictions.groupBy("churn", "prediction").count().orderBy("churn", "prediction").show()

    acc_eval = MulticlassClassificationEvaluator(
        labelCol="churn", predictionCol="prediction", metricName="accuracy"
    )
    print(f"Test Accuracy: {acc_eval.evaluate(predictions):.4f}")

    spark.stop()


if __name__ == "__main__":
    main()
