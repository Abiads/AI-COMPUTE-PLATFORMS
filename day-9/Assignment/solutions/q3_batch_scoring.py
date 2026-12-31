import os

import pandas as pd
from pyspark.sql import SparkSession
from pyspark.sql import functions as F


@F.pandas_udf("double")
def compute_risk_score(
    tenure_months: pd.Series,
    monthly_charges: pd.Series,
    support_calls: pd.Series,
) -> pd.Series:
    raw = (support_calls * 0.20) + (monthly_charges / 100.0 * 0.30) - (tenure_months / 60.0 * 0.40)
    return raw.clip(lower=0.0, upper=1.0).round(4)


def main():
    spark = (
        SparkSession.builder
        .appName("Day09_Q3_PandasUDF_Batch_Scoring")
        .config("spark.sql.shuffle.partitions", "3")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "data", "customers.csv")
    df = spark.read.csv(data_path, header=True, inferSchema=True)

    scored_df = df.withColumn(
        "risk_score",
        compute_risk_score(
            F.col("tenure_months"),
            F.col("monthly_charges"),
            F.col("support_calls"),
        ),
    )

    print("=== Vectorized Pandas UDF Risk Scoring ===")
    scored_df.select(
        "customer_id", "tenure_months", "monthly_charges", "support_calls", "risk_score", "churn"
    ).orderBy(F.desc("risk_score")).show(20, truncate=False)

    spark.stop()


if __name__ == "__main__":
    main()
