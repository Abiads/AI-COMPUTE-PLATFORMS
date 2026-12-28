"""
Day 10 Assignment: Student Performance Prediction with Spark MLlib
==================================================================
- Part A: Ingestion, Imputer inside Pipeline (prevents data leakage), StringIndexer
  with handleInvalid="keep" (handles unseen "SelfPaced"), OneHotEncoder,
  VectorAssembler, and StandardScaler.
- Part B: Compare LogisticRegression (CrossValidator over regParam/maxIter) vs
  RandomForestClassifier (CrossValidator over numTrees/maxDepth) on 80/20 split.
- Part C: Save best PipelineModel to output/student_performance_model, load it,
  score test_data.csv, extract pass_probability via vector_to_array, and write
  output/test_predictions CSV.
"""

import os

from pyspark.ml import Pipeline, PipelineModel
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
from pyspark.ml.functions import vector_to_array
from pyspark.ml.tuning import CrossValidator, ParamGridBuilder
from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def resolve_data_file(base_dir: str, filename: str) -> str:
    local_path = os.path.join(base_dir, "data", filename)
    if os.path.isfile(local_path):
        return local_path
    return os.path.join(os.path.dirname(base_dir), "data", filename)


def main():
    spark = (
        SparkSession.builder
        .appName("Day10 - Student Performance Prediction")
        .config("spark.sql.shuffle.partitions", "3")
        .config("spark.sql.debug.maxToStringFields", "100")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    train_path = resolve_data_file(base_dir, "training_data.csv")
    test_path = resolve_data_file(base_dir, "test_data.csv")
    model_dir = os.path.join(base_dir, "output", "student_performance_model")
    preds_dir = os.path.join(base_dir, "output", "test_predictions")

    # Part A: Load training_data.csv & build preprocessing stages
    raw_train = spark.read.csv(train_path, header=True, inferSchema=True)
    print(f"Loaded training_data.csv: {raw_train.count()} rows")
    raw_train.printSchema()

    # Imputer inside Pipeline prevents test/validation median leakage
    imputer = Imputer(
        inputCols=["previous_score"],
        outputCols=["previous_score_imputed"],
        strategy="median",
    )

    study_idx = StringIndexer(
        inputCol="study_mode", outputCol="study_mode_idx", handleInvalid="keep"
    )
    support_idx = StringIndexer(
        inputCol="parental_support", outputCol="parental_support_idx", handleInvalid="keep"
    )
    ohe = OneHotEncoder(
        inputCols=["study_mode_idx", "parental_support_idx"],
        outputCols=["study_mode_vec", "parental_support_vec"],
    )

    assembler = VectorAssembler(
        inputCols=[
            "attendance_pct",
            "study_hours_per_week",
            "assignments_completed",
            "previous_score_imputed",
            "extracurricular",
            "study_mode_vec",
            "parental_support_vec",
        ],
        outputCol="raw_features",
        handleInvalid="skip",
    )
    scaler = StandardScaler(
        inputCol="raw_features", outputCol="features", withStd=True, withMean=False
    )

    prep_stages = [imputer, study_idx, support_idx, ohe, assembler, scaler]

    # Part B: 80/20 split + CrossValidator comparison (LogisticRegression vs RandomForest)
    train_df, val_df = raw_train.randomSplit([0.8, 0.2], seed=42)
    print(f"Split -> Train: {train_df.count()} rows | Validation: {val_df.count()} rows")

    auc_eval = BinaryClassificationEvaluator(
        labelCol="passed", rawPredictionCol="rawPrediction", metricName="areaUnderROC"
    )
    acc_eval = MulticlassClassificationEvaluator(
        labelCol="passed", predictionCol="prediction", metricName="accuracy"
    )

    # Candidate 1: Logistic Regression with ParamGrid + 3-fold CV
    lr = LogisticRegression(featuresCol="features", labelCol="passed")
    lr_pipeline = Pipeline(stages=prep_stages + [lr])
    lr_grid = (
        ParamGridBuilder()
        .addGrid(lr.regParam, [0.01, 0.1, 1.0])
        .addGrid(lr.maxIter, [20, 50])
        .build()
    )
    lr_cv = CrossValidator(
        estimator=lr_pipeline,
        estimatorParamMaps=lr_grid,
        evaluator=auc_eval,
        numFolds=3,
        seed=42,
    )
    lr_cv_model = lr_cv.fit(train_df)
    lr_best = lr_cv_model.bestModel
    lr_val_preds = lr_best.transform(val_df)
    lr_auc = auc_eval.evaluate(lr_val_preds)
    lr_acc = acc_eval.evaluate(lr_val_preds)

    # Candidate 2: Random Forest with ParamGrid + 3-fold CV
    rf = RandomForestClassifier(featuresCol="features", labelCol="passed", seed=42)
    rf_pipeline = Pipeline(stages=prep_stages + [rf])
    rf_grid = (
        ParamGridBuilder()
        .addGrid(rf.numTrees, [10, 20])
        .addGrid(rf.maxDepth, [4, 6])
        .build()
    )
    rf_cv = CrossValidator(
        estimator=rf_pipeline,
        estimatorParamMaps=rf_grid,
        evaluator=auc_eval,
        numFolds=3,
        seed=42,
    )
    rf_cv_model = rf_cv.fit(train_df)
    rf_best = rf_cv_model.bestModel
    rf_val_preds = rf_best.transform(val_df)
    rf_auc = auc_eval.evaluate(rf_val_preds)
    rf_acc = acc_eval.evaluate(rf_val_preds)

    print("=== Validation Comparison ===")
    print(f"LogisticRegression -> AUC-ROC: {lr_auc:.4f} | Accuracy: {lr_acc:.4f}")
    print(f"RandomForest       -> AUC-ROC: {rf_auc:.4f} | Accuracy: {rf_acc:.4f}")

    if (rf_auc, rf_acc) > (lr_auc, lr_acc):
        best_name = "RandomForestClassifier"
        best_model = rf_best
        best_auc, best_acc = rf_auc, rf_acc
    else:
        best_name = "LogisticRegression"
        best_model = lr_best
        best_auc, best_acc = lr_auc, lr_acc

    print(f"Selected Best Model: {best_name} (AUC-ROC={best_auc:.4f}, Accuracy={best_acc:.4f})")

    # Part C: Persist best PipelineModel, reload, and score test_data.csv
    best_model.write().overwrite().save(model_dir)
    print(f"Saved PipelineModel to: {model_dir}")

    loaded_model = PipelineModel.load(model_dir)
    raw_test = spark.read.csv(test_path, header=True, inferSchema=True)
    print(f"Loaded test_data.csv: {raw_test.count()} rows")

    scored_df = loaded_model.transform(raw_test)
    final_preds = (
        scored_df
        .withColumn("prob_arr", vector_to_array(F.col("probability")))
        .select(
            F.col("student_id"),
            F.col("study_mode"),
            F.col("parental_support"),
            F.col("prediction").cast("int").alias("predicted_passed"),
            F.round(F.col("prob_arr")[1], 4).alias("pass_probability"),
        )
        .orderBy("student_id")
    )

    print("=== Final Test Predictions (test_data.csv) ===")
    final_preds.show(25, truncate=False)

    final_preds.coalesce(1).write.mode("overwrite").option("header", "true").csv(preds_dir)
    print(f"Saved test predictions CSV to: {preds_dir}")

    spark.stop()


if __name__ == "__main__":
    main()
