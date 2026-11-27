import base64
import json
import urllib.request
import urllib.error

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, from_json, coalesce, lit, date_format
from pyspark.sql.types import (
    StructType, StructField, StringType,
    IntegerType, LongType, DoubleType,
    BooleanType, TimestampType
)

KAFKA_SERVER = "kafka:29092"
KAFKA_TOPIC = "medicare-events"

CLICKHOUSE_URL = (
    "http://clickhouse:8123/"
    "?query=INSERT%20INTO%20realtime_dw.medicare_events%20FORMAT%20JSONEachRow"
)

PASSWORD_FILE = "/spark-jobs/clickhouse_password.txt"
CHECKPOINT = "/opt/spark/work-dir/part_e_checkpoint"

with open(PASSWORD_FILE, "r") as f:
    CH_PASSWORD = f.read().strip()

auth = base64.b64encode(
    ("spark_writer:" + CH_PASSWORD).encode("utf-8")
).decode("ascii")

headers = {
    "Authorization": "Basic " + auth,
    "Content-Type": "application/x-ndjson"
}

schema = StructType([
    StructField("event_id", StringType()),
    StructField("ingestion_time", TimestampType()),
    StructField("source_file", StringType()),

    StructField("Rndrng_Prvdr_CCN", StringType()),
    StructField("Rndrng_Prvdr_Org_Name", StringType()),
    StructField("Rndrng_Prvdr_City", StringType()),
    StructField("Rndrng_Prvdr_St", StringType()),
    StructField("Rndrng_Prvdr_State_FIPS", StringType()),
    StructField("Rndrng_Prvdr_Zip5", StringType()),
    StructField("Rndrng_Prvdr_State_Abrvtn", StringType()),
    StructField("Rndrng_Prvdr_RUCA", DoubleType()),
    StructField("Rndrng_Prvdr_RUCA_Desc", StringType()),

    StructField("DRG_Cd", StringType()),
    StructField("DRG_Desc", StringType()),

    StructField("Tot_Dschrgs", LongType()),
    StructField("Avg_Submtd_Cvrd_Chrg", DoubleType()),
    StructField("Avg_Tot_Pymt_Amt", DoubleType()),
    StructField("Avg_Mdcr_Pymt_Amt", DoubleType()),

    StructField("ReportingYear", IntegerType()),

    StructField("DischargeVolumeBand", StringType()),
    StructField("PaymentBand", StringType()),
    StructField("ChargeBand", StringType()),
    StructField("ChargeToPaymentRatio", DoubleType()),

    StructField("HighPaymentFlag", BooleanType()),
    StructField("ProviderVolumeBand", StringType()),
    StructField("StateRegionGroup", StringType()),

    StructField("Tot_Dschrgs_outlier_1_5iqr", BooleanType()),
    StructField("Tot_Dschrgs_outlier_3iqr", BooleanType()),
    StructField("Avg_Submtd_Cvrd_Chrg_outlier_1_5iqr", BooleanType()),
    StructField("Avg_Submtd_Cvrd_Chrg_outlier_3iqr", BooleanType()),
    StructField("Avg_Tot_Pymt_Amt_outlier_1_5iqr", BooleanType()),
    StructField("Avg_Tot_Pymt_Amt_outlier_3iqr", BooleanType()),
    StructField("Avg_Mdcr_Pymt_Amt_outlier_1_5iqr", BooleanType()),
    StructField("Avg_Mdcr_Pymt_Amt_outlier_3iqr", BooleanType()),
    StructField("payment_exceeds_charge", BooleanType())
])

string_columns = [
    "event_id", "source_file",
    "Rndrng_Prvdr_CCN", "Rndrng_Prvdr_Org_Name",
    "Rndrng_Prvdr_City", "Rndrng_Prvdr_St",
    "Rndrng_Prvdr_State_FIPS", "Rndrng_Prvdr_Zip5",
    "Rndrng_Prvdr_State_Abrvtn", "Rndrng_Prvdr_RUCA_Desc",
    "DRG_Cd", "DRG_Desc",
    "DischargeVolumeBand", "PaymentBand", "ChargeBand",
    "ProviderVolumeBand", "StateRegionGroup"
]

output_columns = [
    "event_id", "ingestion_time", "source_file",
    "Rndrng_Prvdr_CCN", "Rndrng_Prvdr_Org_Name",
    "Rndrng_Prvdr_City", "Rndrng_Prvdr_St",
    "Rndrng_Prvdr_State_FIPS", "Rndrng_Prvdr_Zip5",
    "Rndrng_Prvdr_State_Abrvtn", "Rndrng_Prvdr_RUCA",
    "Rndrng_Prvdr_RUCA_Desc", "DRG_Cd", "DRG_Desc",
    "Tot_Dschrgs", "Avg_Submtd_Cvrd_Chrg",
    "Avg_Tot_Pymt_Amt", "Avg_Mdcr_Pymt_Amt",
    "ReportingYear", "DischargeVolumeBand",
    "PaymentBand", "ChargeBand", "ChargeToPaymentRatio",
    "HighPaymentFlag", "ProviderVolumeBand", "StateRegionGroup",
    "Tot_Dschrgs_outlier_1_5iqr",
    "Tot_Dschrgs_outlier_3iqr",
    "Avg_Submtd_Cvrd_Chrg_outlier_1_5iqr",
    "Avg_Submtd_Cvrd_Chrg_outlier_3iqr",
    "Avg_Tot_Pymt_Amt_outlier_1_5iqr",
    "Avg_Tot_Pymt_Amt_outlier_3iqr",
    "Avg_Mdcr_Pymt_Amt_outlier_1_5iqr",
    "Avg_Mdcr_Pymt_Amt_outlier_3iqr",
    "payment_exceeds_charge"
]

def write_to_clickhouse(batch_df, batch_id):
    parsed = batch_df.select(
        from_json(col("value").cast("string"), schema).alias("data")
    )

    valid = parsed.filter(
        col("data.event_id").isNotNull()
    ).select("data.*")

    if valid.limit(1).count() == 0:
        print(f"Batch {batch_id}: no valid records")
        return

    prepared = valid

    for name in string_columns:
        prepared = prepared.withColumn(
            name, coalesce(col(name), lit(""))
        )

    prepared = prepared.withColumn(
        "ingestion_time",
        date_format(col("ingestion_time"), "yyyy-MM-dd HH:mm:ss.SSS")
    )

    prepared = prepared.select(*output_columns)

    records = prepared.toJSON().collect()

    for start in range(0, len(records), 500):
        chunk = records[start:start + 500]
        payload = ("\n".join(chunk) + "\n").encode("utf-8")

        request = urllib.request.Request(
            CLICKHOUSE_URL,
            data=payload,
            headers=headers,
            method="POST"
        )

        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                if response.status != 200:
                    raise RuntimeError(
                        f"ClickHouse returned HTTP {response.status}"
                    )
        except urllib.error.HTTPError as error:
            details = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"ClickHouse insert failed: {details}"
            ) from error

    print(
        f"Batch {batch_id}: successfully inserted "
        f"{len(records)} records into ClickHouse"
    )


if __name__ == "__main__":
    spark = (
        SparkSession.builder
        .appName("MedicareKafkaClickHouseStreaming")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "2")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("WARN")

    print("Starting Medicare Kafka Structured Streaming...")
    print(f"Kafka topic: {KAFKA_TOPIC}")
    print("ClickHouse destination: realtime_dw.medicare_events")

    kafka_stream = (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_SERVER)
        .option("subscribe", KAFKA_TOPIC)
        .option("startingOffsets", "earliest")
        .option("maxOffsetsPerTrigger", "5000")
        .load()
    )

    query = (
        kafka_stream.writeStream
        .foreachBatch(write_to_clickhouse)
        .option("checkpointLocation", CHECKPOINT)
        .start()
    )

    query.awaitTermination()

