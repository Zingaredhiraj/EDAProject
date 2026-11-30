# Build Report — `prepare_site_data.py`

- **Total source files discovered:** 328
- **Charts copied:** Batch=22, Distributed=18, Real-Time=26
- **Reports copied:** 25

## Validation Assertions
- PASS: Batch MLR R² == 0.034435
- PASS: Distributed MLR R² == 0.848503
- PASS: Real-Time Temporal MLR R² == 0.848584
- PASS: Batch Tuned DT Accuracy == 78.55%
- PASS: Distributed Tuned DT Accuracy == 79.52%
- PASS: Real-Time Temporal DT Accuracy == 64.15%
- PASS: 10 Analytical Findings parsed
- PASS: Query Benchmarks verified (Batch JOIN 99.80ms, Distributed JOIN 4.39ms)