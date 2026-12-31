import os

from pyspark.ml import Pipeline
from pyspark.ml.classification import DecisionTreeClassifier
from pyspark.ml.evaluation import MulticlassClassificationEvaluator
from pyspark.ml.feature import StringIndexer, VectorAssembler
from pyspark.ml.tuning import CrossValidator, ParamGridBuilder
from pyspark.sql import SparkSession


def main():
    spark = (
        SparkSession.builder
        .appName("Day09_Q2_Tuned_DecisionTree")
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

    param_grid = (
        ParamGridBuilder()
        .addGrid(dt.maxDepth, [2, 4])
        .build()
    )

    evaluator = MulticlassClassificationEvaluator(
        labelCol="churn", predictionCol="prediction", metricName="accuracy"
    )

    cv = CrossValidator(
        estimator=pipeline,
        estimatorParamMaps=param_grid,
        evaluator=evaluator,
        numFolds=2,
        seed=42,
    )

    train_df, test_df = df.randomSplit([0.8, 0.2], seed=42)
    cv_model = cv.fit(train_df)

    best_dt_model = cv_model.bestModel.stages[-1]
    best_depth = best_dt_model.getMaxDepth()
    predictions = cv_model.bestModel.transform(test_df)
    accuracy = evaluator.evaluate(predictions)

    print(f"Best maxDepth selected: {best_depth}")
    print(f"Tuned Test Accuracy   : {accuracy:.4f}")
    predictions.select("customer_id", "churn", "prediction", "probability").show(truncate=False)

    spark.stop()


if __name__ == "__main__":
    main()
