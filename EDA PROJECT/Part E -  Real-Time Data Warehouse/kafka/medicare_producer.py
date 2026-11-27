import argparse
import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from kafka import KafkaProducer

CSV_FILE = Path(
    r"C:\Users\Admin\Downloads\EDA final Project\reports\data_quality\final_audit\curated\medimetrics_curated.csv"
)

BOOTSTRAP_SERVERS = "localhost:9092"
TOPIC = "medicare-events"

INTEGER_FIELDS = {
    "Tot_Dschrgs",
    "ReportingYear",
}

FLOAT_FIELDS = {
    "Rndrng_Prvdr_RUCA",
    "Avg_Submtd_Cvrd_Chrg",
    "Avg_Tot_Pymt_Amt",
    "Avg_Mdcr_Pymt_Amt",
    "ChargeToPaymentRatio",
}

BOOLEAN_FIELDS = {
    "HighPaymentFlag",
    "Tot_Dschrgs_outlier_1_5iqr",
    "Tot_Dschrgs_outlier_3iqr",
    "Avg_Submtd_Cvrd_Chrg_outlier_1_5iqr",
    "Avg_Submtd_Cvrd_Chrg_outlier_3iqr",
    "Avg_Tot_Pymt_Amt_outlier_1_5iqr",
    "Avg_Tot_Pymt_Amt_outlier_3iqr",
    "Avg_Mdcr_Pymt_Amt_outlier_1_5iqr",
    "Avg_Mdcr_Pymt_Amt_outlier_3iqr",
    "payment_exceeds_charge",
}


def convert_value(field, value):
    if value is None or value.strip() == "":
        return None

    value = value.strip()

    if field in INTEGER_FIELDS:
        return int(value)

    if field in FLOAT_FIELDS:
        return float(value)

    if field in BOOLEAN_FIELDS:
        return value.lower() == "true"

    return value


def create_producer():
    return KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        value_serializer=lambda value: json.dumps(
            value, ensure_ascii=False, allow_nan=False
        ).encode("utf-8"),
        acks="all",
        retries=5,
        linger_ms=10,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Stream curated Medicare CSV records to Kafka."
    )
    parser.add_argument("--limit", type=int, default=0,
                        help="Maximum records to send; 0 means all.")
    parser.add_argument("--skip", type=int, default=0, help="Number of CSV records to skip.")
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--delay", type=float, default=0.05,
                        help="Delay in seconds between batches.")
    args = parser.parse_args()

    if not CSV_FILE.exists():
        raise FileNotFoundError(f"CSV not found: {CSV_FILE}")

    producer = create_producer()
    sent = 0

    try:
        with CSV_FILE.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)

            for row_index, row in enumerate(reader):
                if row_index < args.skip:
                    continue
                event = {
                    "event_id": f"medicare-{args.skip + sent + 1:06d}",
                    "ingestion_time": datetime.now(
                        timezone.utc
                    ).isoformat(timespec="milliseconds"),
                    "source_file": CSV_FILE.name,
                }

                for field, value in row.items():
                    event[field] = convert_value(field, value)

                producer.send(TOPIC, value=event)
                sent += 1

                if sent % args.batch_size == 0:
                    producer.flush()
                    print(f"Published {sent} records")
                    if args.delay > 0:
                        time.sleep(args.delay)

                if args.limit > 0 and sent >= args.limit:
                    break

        producer.flush()
        print(f"SUCCESS: Published {sent} Medicare records to '{TOPIC}'.")

    finally:
        producer.close()


if __name__ == "__main__":
    main()

