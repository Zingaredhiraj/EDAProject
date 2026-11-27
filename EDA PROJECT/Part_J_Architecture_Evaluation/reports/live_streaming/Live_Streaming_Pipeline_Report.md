# Live Streaming Data Warehouse Pipeline
## Technical Implementation and Testing Report

**Project:** Medicare Provider Analytics  
**Date:** 22 November 2026  
**Status:** End-to-end streaming test successful

---

## 1. Introduction

This component demonstrates a separate real-time data ingestion pipeline
for the Medicare Provider Analytics project.

The pipeline uses Apache Kafka for event ingestion, Apache Spark Structured
Streaming for processing, and ClickHouse for analytical storage.

The live demonstration uses synthetic test events and a separate set of
Kafka, Spark checkpoint, and ClickHouse resources. The original Part E
streaming pipeline is preserved.

## 2. Architecture

The data flow is:

Synthetic JSON Event Producer
        |
        v
Apache Kafka
Topic: medicare-events-live-demo
        |
        v
Apache Spark Structured Streaming
Script: medicare_live_demo.py
        |
        v
ClickHouse
Table: realtime_dw.medicare_events_live_demo

## 3. Technologies

- Apache Kafka: event ingestion and message streaming
- Apache Spark 3.5.6: structured streaming processing
- Scala 2.12.18: Spark runtime compatibility
- Java 11: execution environment
- ClickHouse: analytical database
- Docker: containerized execution environment
- PowerShell: pipeline administration and testing

## 4. Implementation Details

### Kafka

Topic: medicare-events-live-demo

The live demo uses a separate Kafka topic with one partition.

### Spark

Script:
`/spark-jobs/medicare_live_demo.py`

Checkpoint:
`/opt/spark/work-dir/medicare_live_demo_checkpoint`

The application consumes JSON events from Kafka and writes processed
records into the separate ClickHouse demo table.

### ClickHouse

Database: realtime_dw

Table: medicare_events_live_demo

The table uses the same column structure as the original
medicare_events table.

## 5. End-to-End Testing

Synthetic JSON events were published to the dedicated Kafka topic.

Observed test results:

| Component | Observed result |
|---|---|
| Kafka topic messages | 5 |
| Spark successful insert batches | 5 |
| ClickHouse total rows | 5 |
| Spark application | Running during verification |
| Displayed Spark errors | None |

### ClickHouse event distribution

| Event ID | Row count |
|---|---:|
| demo-test-001 | 3 |
| demo-test-002 | 1 |
| demo-test-003 | 1 |
| Total | 5 |

The duplicate demo-test-001 records resulted from repeated test
producer executions. These are synthetic demonstration records,
not distinct real Medicare provider observations.

The test confirms that Kafka messages were consumed by Spark and
inserted into ClickHouse.

## 6. Isolation and Data Protection

The live demo uses separate resources:

- Kafka topic: medicare-events-live-demo
- Spark script: medicare_live_demo.py
- Spark checkpoint: medicare_live_demo_checkpoint
- ClickHouse table: medicare_events_live_demo

The original Kafka topic, Spark script, checkpoint, and ClickHouse
table were not modified during this demonstration.

## 7. Limitations

- The demonstration uses synthetic test events.
- The test contains duplicate event IDs.
- Five messages demonstrate basic end-to-end functionality but do
  not establish production-scale throughput or fault tolerance.
- Production deployment would require additional monitoring,
  recovery testing, security review, and load testing.

## 8. Conclusion

The separate live demonstration successfully verified the data flow
from Kafka through Spark Structured Streaming into ClickHouse.

The observed Kafka message count, Spark insertion logs, and ClickHouse
row count provide evidence of successful end-to-end processing.

The original project pipeline remains isolated from the demonstration.

---

**Report:** Live Streaming Data Warehouse Pipeline  
**Project:** Medicare Provider Analytics
