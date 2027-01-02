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

agg_df.show()

output_path = "output/endpoint_metrics.parquet"
agg_df.write.mode("overwrite").parquet(output_path)

parquet_df = spark.read.parquet(output_path)
parquet_df.printSchema()
parquet_df.show()

spark.stop()
