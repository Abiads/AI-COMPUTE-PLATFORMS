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

summary_df.show()

output_path = "output/sales_report.parquet"
summary_df.write.mode("overwrite").parquet(output_path)

read_df = spark.read.parquet(output_path)
read_df.printSchema()
read_df.show()

spark.stop()
