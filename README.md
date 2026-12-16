# Anomaly detection lab

You teach Beacon what "normal" looks like for a table. Then you load 10 times more rows.
Beacon flags it as an anomaly.

```
 1,000 rows                                10,000 rows
     |                                          |
  ingest -> baseline -> load more rows -> ingest -> ANOMALY
```

**Time:** about 45 minutes. Most of it is waiting for the connector to install.
**Do it once.** Beacon keeps anomaly history and has no reset.

## Pick a lab

| Lab | Data | Full guide |
|---|---|---|
| **Postgres table** (start here) | A Postgres container on your laptop | [anomaly-demo/STUDENT-GUIDE-POSTGRES.md](anomaly-demo/STUDENT-GUIDE-POSTGRES.md) |
| Local CSV file | A CSV file on your laptop | [anomaly-demo/STUDENT-GUIDE.md](anomaly-demo/STUDENT-GUIDE.md) |

The rest of this page is the short version of the Postgres lab.
The full guide has every screen, every check and a longer troubleshooting table.

## What you need

| You need | Check |
|---|---|
| Tenant URL and student id from your handout | |
| A remote executor on your laptop, **Healthy** (from an earlier lab). Its agent ID is the name on its card | Beacon, **Admin**, **Remote Executors** |
| Docker | `docker ps` works |
| Python 3 | `python3 --version` |
| An admin access token | Beacon, **Settings**, **Access Tokens**, **Generate new token**. It shows once |
| This repo on your laptop | `git clone <repo url>` |

Keep tokens and passwords private. Do not paste them in chat.

### Windows only

Run every command in the **Ubuntu (WSL)** terminal. Do not use PowerShell, cmd or Git Bash.

1. PowerShell as administrator: `wsl --install -d Ubuntu`. Restart. Open **Ubuntu** and make a user name and password.
2. Install Docker Desktop. **Settings > Resources > WSL integration**: turn on **Ubuntu**. **Apply & restart**.
3. In Ubuntu: `docker version` must print a Client and a Server section.
4. Clone this repo into your Ubuntu home folder (`~`). Do not use `/mnt/c/...`. It is slow and breaks file permissions.

## The steps

Replace `<id>` with your student id, like `s07`.

### 1. Start Postgres and load 1,000 rows

```bash
cd <repo folder>/lab
chmod +x *.sh initdb/*.sh
./preflight.sh <cloud endpoint from your handout>
./up.sh <id>
./load-orders.sh small
```

| You see | Pass |
|---|---|
| `All checks passed.` | Yes |
| `Postgres and Vault are ready.` and a block with the **Postgres password** | Yes. Copy the password to a text file |
| `daily_orders now has 1000 rows` | Yes |

Ignore the line `Next: ./vault-setup.sh`. A `lab-vault` container also starts. You do not use it.

### 2. Install the PostgreSQL connector on your executor

Beacon, **Admin**, **Remote Executors**, click your executor card, **Deploy Connector**.
**Connector**: **PostgreSQL**. **Version**: the first one. Click **Deploy**.
Wait until **State** says **Installed**. This takes several minutes. Skip this step if it is already installed.

### 3. Save the password as a secret

Beacon, **Data Sources**, **Secrets** tab, **Create secret**.
**Name**: `LAB_PG_PASSWORD`. **Value**: the Postgres password from Step 1. Click **Create**.
Do not use **Register secret**. That one is for a vault.

### 4. Add the data source

Beacon, **Data Sources**, **Sources** tab, **Create source**, **Postgres**, **YAML**.
Delete everything in the box. Paste this:

```yaml
source:
  type: postgres
  config:
    host_port: "host.docker.internal:5432"
    database: labdb
    username: lab_reader
    password: "${LAB_PG_PASSWORD}"
    include_tables: true
    include_views: false
    schema_pattern:
      allow:
        - "^public$"
    table_pattern:
      allow:
        - "labdb.public.daily_orders"
    profiling:
      enabled: true
      profile_table_level_only: true
    profile_pattern:
      allow:
        - "labdb.public.daily_orders"
```

Check the spaces. The editor sometimes changes them.

| Line | Spaces before it |
|---|---|
| `source:` | 0 |
| `type`, `config` | 2 |
| `host_port`, `database`, `username`, `password`, `include_tables`, `include_views`, `schema_pattern`, `table_pattern`, `profiling`, `profile_pattern` | 4 |
| `allow:`, `enabled`, `profile_table_level_only` | 6 |
| the `- "..."` list lines | 8 |

Click **Next**. **Sync Schedule**: turn **Run on a schedule** off. **Next**. **Finish up**:

- **Name**: `anomaly-demo-postgres-<id>`
- **Advanced**, **Executor ID**: your agent ID. Do not leave it empty or on `default`. That runs on BMC's side, and BMC cannot see your laptop.

Click **Save & Run**.

### 5. First ingestion

**Data Sources**, **Run History**, open your run. Wait for **Succeeded** (1 to 3 minutes).
Then find the table: **Catalog**, search `daily_orders`. Its full name is `labdb.public.daily_orders`.

### 6. Load the baseline

Beacon needs 7 days of history to learn. This adds 30 days of fake history around 1,000 rows.
It cannot be undone. Run it once. Do it after the table shows in the Catalog.

```bash
cd <repo folder>/anomaly-demo
export ANOMALY_TOKEN='<your access token>'
python3 seed_baseline.py --tenant-url https://<tenant>.platform.bmc.com \
  --rows 1000 --no-freshness \
  --urn 'urn:li:dataset:(urn:li:dataPlatform:postgres,labdb.public.daily_orders,PROD)'
```

Type `yes`. You see `ROW_COUNT status=MATURE` and a band of about 900 to 1,100.
`SIZE ... LEARNING` is normal.

### 7. Load 10,000 rows

```bash
cd <repo folder>/lab
./load-orders.sh big
```

You see `daily_orders now has 10000 rows`. Beacon does not know yet.

### 8. Second ingestion

**Data Sources**, **Sources** tab, find `anomaly-demo-postgres-<id>`, click **Run**.
In **Run History**, wait for **Succeeded**. Then wait one more minute.

### 9. See the anomaly

In the **Catalog**, open the table. **Quality**, then **Anomaly Detection**.
The events table has a new **OPEN** row. Expected about 900 to 1,100. Actual 10,000.

Or run the check. You want four `PASS` lines:

```bash
cd <repo folder>/anomaly-demo
python3 verify.py --tenant-url https://<tenant>.platform.bmc.com --dataset labdb.public.daily_orders
```

```
PASS  row count is profiled
PASS  baseline is loaded (7+ days)
PASS  anomaly is open
PASS  an OPEN event was recorded
```

In the events table, choose **Confirm Anomaly** or **False Positive**.

## If something goes wrong

| You see | Do |
|---|---|
| `Recipe contains plaintext secrets` | Use `password: "${LAB_PG_PASSWORD}"`. Make the secret in Step 3 |
| `No version pin for connector 'postgres'` | The connector is not installed. Do Step 2. Wait for **Installed**. Run again |
| A validation or `Invalid recipe` error | The spaces are wrong. Compare with the table in Step 4 |
| Run **Succeeded** but no table, or the log shows `pod=beacon-actions` | **Executor ID** is `default`. Edit the source. Set it to your agent ID |
| `password authentication failed` | The secret has the wrong password. It changes after `./down.sh` and `./up.sh`. Edit `LAB_PG_PASSWORD` |
| `seed_baseline.py`: "Row count skipped" | You ran it before. The history stays. Go to Step 7 |
| `The token was refused` | Make a new access token with an admin account |
| `verify.py` shows `FAIL` on the anomaly line | Do Steps 7 and 8 in that order. Wait one minute. Run it again |
| `./up.sh` says port 5432 or 8200 is in use | Another program uses it. Stop it, or run `./down.sh` if it is an old lab container |
| `docker: command not found` in Ubuntu | Docker Desktop WSL integration is off. Do step 2 of "Windows only" |

## Clean up

1. **Data Sources**: delete `anomaly-demo-postgres-<id>`.
2. **Secrets** tab: delete `LAB_PG_PASSWORD`.
3. In `lab/`: `./down.sh`. It removes the Postgres and Vault containers.
4. Delete your access token (**Settings**, **Access Tokens**) and your text file with the password.

The anomaly history of the table stays in the tenant. It is harmless.

## What is in this repo

| Folder | What is in it |
|---|---|
| `anomaly-demo/` | The two guides, `seed_baseline.py`, `verify.py`, the CSV lab files |
| `lab/` | Docker scripts: `up.sh`, `down.sh`, `preflight.sh`, `load-orders.sh` |
