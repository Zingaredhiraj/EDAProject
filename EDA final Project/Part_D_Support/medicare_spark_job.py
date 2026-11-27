from pyspark.sql import SparkSession
from pyspark.sql.functions import count, sum as sum_, round as round_

spark = SparkSession.builder \
    .appName("Medicare-Spark-to-Citus") \
    .getOrCreate()

url = "jdbc:postgresql://citus_master:5432/medicare_distributed_dw"

properties = {
    "user": "postgres",
    "password": "citus123",
    "driver": "org.postgresql.Driver",
    "fetchsize": "10000"
}

print("STEP 1: Reading Medicare fact data from Citus")

source = spark.read.jdbc(
    url=url,
    table="dw.fact_medicare",
    properties=properties
)

source_count = source.count()
print("Source records:", source_count)

print("STEP 2: Aggregating records using Spark")

result = source.groupBy("provider_key", "year_key").agg(
    count("*").alias("record_count"),
    sum_("total_discharges").alias("total_discharges"),
    round_(sum_("avg_total_payment") / count("*"), 2).alias("avg_payment")
)

result_count = result.count()
print("Aggregated records:", result_count)

print("STEP 3: Writing Spark output to Citus")

result.write.jdbc(
    url=url,
    table="dw.spark_provider_year_summary",
    mode="append",
    properties=properties
)

print("STEP 4: Spark processing completed successfully")
print("Source rows:", source_count)
print("Output rows:", result_count)

spark.stop()
