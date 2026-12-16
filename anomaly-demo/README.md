# anomaly-demo

Lab: flag a 10x bigger CSV with anomaly detection.

| File | Job |
|---|---|
| `STUDENT-GUIDE.md` | The lab for a local CSV file (S3 and Local files connector) |
| `STUDENT-GUIDE-POSTGRES.md` | The lab for a Postgres table. Row count comes from profiling |
| `recipe.yml` | s3 / local files recipe, profiling off |
| `report_file_size.py` | Counts the file rows and reports them |
| `make_small_file.py` | Builds the small file from the big one |
| `data/na_customer_orders_small.csv`, `data/na_customer_orders_big.csv` | 1,007 and 10,070 rows, 33 columns |
| `seed_baseline.py` | 30 days of fake row counts and update times. Run before the first ingestion |
| `verify.py` | PASS or FAIL for each step |
| `anomaly_api.py` | Shared tenant client |

Tested on se1 (2026-12-16):
- Profiling on fails (no pandas or PySpark in the connector). Rows come from `report_file_size.py`.
- A run on the default executor shows Succeeded with 0 events (log: `pod=beacon-actions`). Set the Executor ID to the agent.
- The agent needs the s3 connector installed first (`No version pin for connector 's3'` otherwise).
- Local path is `/app/data/files/...`, inside the agent. `agent-data` is already mounted there.
- Dataset name is `app/data/files/na_customer_orders.csv`. Use `--dataset na_customer_orders`.
- First report creates the ROW_COUNT check. Seed then gives MATURE, band 906 to 1,108.

Open items:
- Swap, second ingestion and second report: the anomaly itself is not yet confirmed.
- Does an OPEN anomaly send an alert? Only the event is confirmed.
