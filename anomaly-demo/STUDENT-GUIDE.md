# Lab: Catch a 10x bigger file with anomaly detection

You watch one CSV file on your laptop. You teach Beacon what "normal" looks like.
Then you swap in a file with 10 times more rows. Beacon flags it.

```
 small file                                    big file
  1,007 rows                                    10,070 rows
     |                                              |
  baseline -> ingest -> report rows -> swap -> ingest -> report rows -> ANOMALY
```

## Before you start
- Your tenant URL, from your handout (example: `https://se1.platform.bmc.com`).
- Your remote agent is running on your laptop (done in an earlier lab).
- The **S3 and Local files** connector is installed on your agent (see Step 1).
- Python 3 on your laptop.
- This folder: `anomaly-demo/`.
- An admin access token: **Settings, Access Tokens, Generate new token**.

## The files
| File | Rows | Columns | Use |
|---|---|---|---|
| `data/na_customer_orders_small.csv` | 1,007 | 33 | Normal file |
| `data/na_customer_orders_big.csv` | 10,070 | 33 | 10 times bigger |

Same 33 columns. Only the row count changes.

## How the pieces fit
```
 your laptop                         your remote agent (Docker)
 <AGENT_FOLDER>/agent-data/files/ -> /app/data/files/   <- the recipe reads this path
        na_customer_orders.csv            na_customer_orders.csv
```
- Your agent already mounts its `agent-data` folder as `/app/data`. No new mount is needed.
- The recipe uses the path **inside the agent**: `/app/data/files/na_customer_orders.csv`.
- The ingestion reads the file and its 33 columns. It does not count rows in this lab,
  because counting rows needs Spark. So `report_file_size.py` counts them and tells Beacon.

## Step 1. Install the connector on your agent
A new agent has no connectors. It cannot run a data source until you add one.
The first install downloads a large file and builds a Python environment. **It takes several minutes.**

1. In **Beacon**, open **Admin**, then **Remote Executors**.
2. Click your agent's card to open it. The page title shows your agent's name.
3. Find the **Connectors** table. It has the columns Name, Installed, Latest available, State, Last run, Memory.
4. If **S3 and Local files** is already listed with State **Installed**, go to Step 2.
5. Click **Deploy Connector** (top right of that table).
6. In the dialog **Deploy Connector**:
   - **Connector**: choose **S3 and Local files**.
   - **Version**: leave the first one. It ends with **(Latest)**.
7. Click **Deploy**. The connector appears in the table.
8. Wait until the **State** column says **Installed**. It says **Installing** first. Do not go on while it says Installing.

| You see | Pass |
|---|---|
| **S3 and Local files**, State **Installing**, then **Installed** (about 5 minutes or more) | Yes |
| State stays **Installing** for over 15 minutes | No. Check the agent card says **Healthy**. Tell your facilitator |

If you skip this, the data source run fails at once with `No version pin for connector 's3'`.

## Step 2. Load the baseline (do this before the first ingestion)
```bash
export ANOMALY_TOKEN='<your access token>'
python3 seed_baseline.py --tenant-url https://<tenant>.platform.bmc.com \
  --file data/na_customer_orders_small.csv
```
- Type `yes`.
- You see `ROW_COUNT status=MATURE` and a band around 1,007 rows (about 906 to 1,108).
- You also see a `FRESHNESS` check with a band around 24 hours.

It loads 30 days of two things: row counts and file update times. Both are fake.
They are built from your real file, so 1,007 rows and a daily update are "normal".

Why first? Beacon only accepts update times that are newer than the last one it saw.
The first ingestion sets the newest update time to now. Do the history before it.
This step cannot be undone. Run it once.

## Step 3. Put the small file in place
`<AGENT_FOLDER>` is the folder where you started your agent (it holds `run.sh` and `agent-data`).

```bash
mkdir -p <AGENT_FOLDER>/agent-data/files
chmod 777 <AGENT_FOLDER>/agent-data/files
cp data/na_customer_orders_small.csv  <AGENT_FOLDER>/agent-data/files/na_customer_orders.csv
```

## Step 4. Add the data source
1. In **Beacon**, open **Data Sources**. On the **Sources** tab click **Create source**. The wizard is titled **Connect Data Source**.
2. Step **Choose Data Source**: click **S3 and Local files**.
3. Step **Configure Connection**: click **YAML**. Select everything in the recipe box and delete it. Paste this recipe:

```yaml
source:
  type: s3
  config:
    platform: file
    path_specs:
      - include: "/app/data/files/na_customer_orders.csv"
    env: "PROD"
    profiling:
      enabled: false
```

4. Check the spaces. Wrong spaces are the most common mistake.

   | Line | Spaces before it |
   |---|---|
   | `source:` | 0 |
   | `type: s3`, `config:` | 2 |
   | `platform`, `path_specs`, `env`, `profiling` | 4 |
   | `- include: ...`, `enabled: false` | 6 |

   The list line starts with a plain `-` and then a space. If the editor changes your spaces,
   type the `path_specs` lines by hand.
5. Keep `profiling` set to `enabled: false`. Click **Next**.
6. Step **Sync Schedule**: turn **Run on a schedule** off. Click **Next**.
7. Step **Finish up**:
   - **Name**: `na-customer-orders`.
   - Open **Advanced**. Set **Executor ID** to your agent ID (the `--agent-id` you gave `run.sh`).
   - Do not leave **Executor ID** empty or on `default`. `default` runs on BMC's side, and BMC cannot see your laptop.
8. Click **Save & Run**.

## Step 5. First ingestion
1. Run the data source. Wait for **Succeeded**.
2. Open the run log. It must **not** say `No metadata was produced by the source`.
3. Search the Catalog for `na_customer_orders`. The dataset is named
   `app/data/files/na_customer_orders.csv`. It has 33 columns.

## Step 6. Report the rows
```bash
export ANOMALY_TOKEN='<your access token>'
python3 report_file_size.py --tenant-url https://<tenant>.platform.bmc.com \
  --file data/na_customer_orders_small.csv --dataset na_customer_orders
```
You see `Reported 1007 rows` and a `ROW_COUNT` check.

## Step 7. Swap the file
```bash
cp data/na_customer_orders_big.csv  <AGENT_FOLDER>/agent-data/files/na_customer_orders.csv
```
Same name. Same folder. Only the content changes.

## Step 8. Second ingestion
Run the data source again by hand. Wait for **Succeeded**.

## Step 9. Report the rows again
```bash
python3 report_file_size.py --tenant-url https://<tenant>.platform.bmc.com \
  --file data/na_customer_orders_big.csv --dataset na_customer_orders
```
You see `Reported 10070 rows`. The `ROW_COUNT` check shows an open anomaly.

## Step 10. See the anomaly
1. Open the dataset, then **Quality**, then **Anomaly Detection**.
2. The events table has a new **OPEN** row. Expected about 960 to 1,050. Actual 10,070.
3. On the row count chart, today sits far above the band.

Or run the check. You want four `PASS` lines:
```bash
python3 verify.py --tenant-url https://<tenant>.platform.bmc.com --dataset na_customer_orders
```

## Step 11. Judge it
In the events table, choose **Confirm Anomaly** or **False Positive**.

## If something goes wrong
| Problem | Fix |
|---|---|
| Run fails: `No version pin for connector 's3'` | The connector is not installed on your agent yet. Do Step 1. Wait for **Installed**. Run again |
| Run fails: `path_specs  Input should be a valid list` | The list line is wrong. Use a plain `-`, then a space, then `include:`. Check the spaces in Step 4 |
| Run fails: `path_specs  Field required` | `path_specs` is at the wrong indent. It must have 4 spaces, like `platform` |
| Run fails: `PySpark is not installed` | `profiling` is on. Set `enabled: false` |
| **Succeeded**, but `No metadata was produced` and no dataset | The run was on the cloud (log shows `pod=beacon-actions`), or the file path is wrong. Edit the source. In **Advanced**, set **Executor ID** to your agent ID. Check the file is in `agent-data/files/` |
| "No dataset matches" | Search the Catalog. Use `--dataset na_customer_orders` |
| `seed_baseline.py` says "already has history" or "Freshness skipped" | The dataset was ingested or seeded before. The history stays. Go on to the next step. To redo it, use a new file name |
| `The token was refused` | Make a new token with an admin account |
| No anomaly after Step 9 | Run `verify.py`. Refresh the Quality tab |
| Chart shows nothing red | The mark is faint. Look at the events table |

## Clean up
Delete the data source and the dataset when you are done.
