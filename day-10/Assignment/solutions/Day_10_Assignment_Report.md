# Day 10 Assignment Report — Student Performance Prediction with Spark MLlib

## Deliverables
- **Script:** [assignment_student_performance.py](assignment_student_performance.py)
- **Saved Model:** `output/student_performance_model/`
- **Predictions CSV:** `output/test_predictions/part-00000-*.csv`

---

## R&D Answers

### 1. Why place `Imputer` inside the `Pipeline` instead of computing the median on the whole dataset before splitting?
Computing the median on the entire dataset before `randomSplit` causes **data leakage** — statistics from validation/test rows leak into training imputation, giving overly optimistic validation metrics. Placing `Imputer(strategy="median")` inside the `Pipeline` ensures the median is learned **only from `train_df`** during `fit()` and applied consistently during `transform()` on validation and `test_data.csv`.

### 2. Handling Unseen Categories (`SelfPaced` in `test_data.csv`)
Both `StringIndexer` stages (`study_mode` and `parental_support`) use `handleInvalid="keep"`, assigning unseen categories like `SelfPaced` to a dedicated extra index bucket instead of throwing a runtime exception during `transform()`.

### 3. Extracting `pass_probability` (`vector_to_array`)
MLlib classifiers output `probability` as a `Vector` (`[P(0), P(1)]`). Using `pyspark.ml.functions.vector_to_array(F.col("probability"))[1]` converts it to a SQL array so `P(passed=1)` can be cleanly rounded (`F.round(..., 4)`) and exported to CSV.

---

## Verified Execution Output (`./submit.sh assignment_student_performance.py`)
- **Dataset:** `training_data.csv` (`80` rows → `Train: 63`, `Validation: 17`), `test_data.csv` (`20` rows).
- **3-Fold `CrossValidator` Comparison:**
  - `LogisticRegression` (`regParam=[0.01, 0.1, 1.0]`, `maxIter=[20, 50]`): `AUC-ROC = 1.0000`, `Accuracy = 1.0000`
  - `RandomForestClassifier` (`numTrees=[10, 20]`, `maxDepth=[4, 6]`): `AUC-ROC = 1.0000`, `Accuracy = 1.0000`
  - **Selected Best Model:** `LogisticRegression` (`AUC-ROC=1.0000`, `Accuracy=1.0000`)

### Final Test Predictions (`output/test_predictions/`)
```csv
student_id,study_mode,parental_support,predicted_passed,pass_probability
SE001,Offline,High,1,0.9972
SE002,Online,Low,0,0.0018
SE003,SelfPaced,Medium,1,0.9638
SE004,Online,Low,0,0.0041
SE005,Offline,High,1,0.9989
SE006,Online,Low,0,9.0E-4
SE007,Hybrid,High,1,0.9938
SE008,SelfPaced,Low,0,0.0198
SE009,Offline,High,1,0.9966
SE010,Online,Low,0,0.0023
SE011,Hybrid,Medium,1,0.988
SE012,Online,Low,0,0.0011
SE013,Offline,High,1,0.9984
SE014,Online,Low,0,0.0052
SE015,Offline,High,1,0.9941
SE016,Online,Low,0,0.0035
SE017,Hybrid,High,1,0.9951
SE018,Online,Low,0,6.0E-4
SE019,Hybrid,Medium,1,0.983
SE020,Online,Low,0,0.0072
```
