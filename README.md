# Anomaly detection lab

## What you demo

Beacon watches how big a table is, every day. It learns the normal size.
When the table suddenly gets 10 times bigger, Beacon opens an **anomaly**.

In this lab you prove it:

- A Postgres table on your laptop starts with **1,000 rows**.
- Your **remote executor** profiles the table. Profiling reads the row count and sends it to Beacon. You do not count rows.
- You load **30 days of history** around 1,000 rows. Beacon learns a normal band of about 900 to 1,100.
- You load **10,000 rows** and run again. 10,000 is far outside the band, so Beacon flags it.

## How it works end to end

### The pieces

```mermaid
flowchart LR
  subgraph L["YOUR LAPTOP (Docker)"]
    P["lab-postgres<br/>table daily_orders<br/>1,000 rows, then 10,000"]
    X["Remote executor<br/>profiles the table<br/>reads the row count"]
    S["seed_baseline.py<br/>adds 30 days of history"]
    V["verify.py<br/>checks the result"]
    X -->|"reads as lab_reader"| P
  end
  subgraph B["YOUR TENANT (BMC)"]
    D["Beacon Data Sources<br/>secret and data source"]
    A["Anomaly detection<br/>one reading per day<br/>learns the normal band"]
    Q["Catalog, Quality tab<br/>events and chart"]
  end
  X <-->|"HTTPS, outbound only<br/>polls for tasks, sends the row count"| D
  D --> A
  S -->|"HTTPS and your access token"| A
  V -->|"HTTPS and your access token"| A
  A --> Q
```

### Step by step

```mermaid
sequenceDiagram
  autonumber
  actor S as You
  participant P as Postgres (laptop)
  participant E as Executor (laptop)
  participant B as Beacon (BMC)
  participant A as Anomaly detection (BMC)
  S->>P: Load 1,000 rows
  S->>B: Save the password as a secret, create the data source with profiling on
  S->>B: Run the data source
  E->>B: Poll for tasks (outbound HTTPS)
  B-->>E: Task, with the secret placeholder
  E->>P: Connect as lab_reader, profile the table
  P-->>E: Row count 1,000
  E->>B: Send the profile
  B->>A: Reading for today: 1,000. Status LEARNING (needs 7 days)
  S->>A: Run seed_baseline.py. 30 days of history around 1,000
  A-->>S: Status MATURE. Normal band about 900 to 1,100
  S->>P: Load 10,000 rows
  S->>B: Run the data source again
  E->>P: Profile the table
  P-->>E: Row count 10,000
  E->>B: Send the profile
  B->>A: Reading for today: 10,000
  A-->>S: 10,000 is far above the band. Anomaly OPEN, event recorded
  S->>A: Run verify.py, or open the Quality tab
```

### Who does what

| Part | Job |
|---|---|
| `load-orders.sh` | Makes the table `daily_orders` with 1,000 or 10,000 rows |
| Remote executor | Connects to Postgres, profiles the table, sends the row count to Beacon. Only the executor can reach your laptop |
| Beacon secret `LAB_PG_PASSWORD` | Holds the database password. Beacon keeps this value. This lab has no vault |
| Anomaly detection | Keeps one reading per day. After 7 days it computes a normal band. A reading outside the band opens an anomaly |
| `seed_baseline.py` | Fills in 30 days of fake history, because you cannot wait 7 real days |
| `verify.py` | Prints four PASS lines when everything worked |

### What proves it works

- `verify.py` prints four `PASS` lines.
- The Quality tab shows an **OPEN** event: expected about 900 to 1,100, actual 10,000.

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

**Postgres runs in Docker. Do not install Postgres on your laptop.** The script `lab/up.sh` pulls the image, starts the container and creates the database and users (Step 1).

| You need | Check |
|---|---|
| Tenant URL and student id from your handout | |
| An admin account on your tenant | You can open **Admin** in the left menu |
| A remote executor on your laptop, **Healthy** (from an earlier lab) | See "Check your executor" below |
| Docker with Compose v2 | `docker version` and `docker compose version` both print a version |
| Python 3 | `python3 --version` prints 3.x |
| `curl` and `unzip` | `curl --version` and `unzip -v` print a version |
| An admin access token | Beacon, **Settings**, **Access Tokens**, **Generate new token**. Make it before Step 6. It shows once |
| 10 GB free disk and 4 GB memory for Docker | `./preflight.sh` checks this in Step 1 |
| This lab on your laptop | `git clone <repo url>`. Or **Code**, **Download ZIP**, then unzip. The repo is private. Ask your facilitator for access |

Keep tokens and passwords private. Do not paste them in chat.

### Install the tools

| Tool | macOS | Windows (inside Ubuntu, see below) | Linux |
|---|---|---|---|
| Docker | Install Docker Desktop from docker.com. Start it | Install Docker Desktop on Windows. Turn on WSL integration (below) | Install Docker Engine and the Compose plugin: docs.docker.com/engine/install |
| Python 3 | Already there, or `brew install python` | `sudo apt update && sudo apt install -y python3` | `sudo apt install -y python3` |
| curl, unzip | Already there | `sudo apt install -y curl unzip` | `sudo apt install -y curl unzip` |

### Windows only: set up WSL once

Run every command in this lab in the **Ubuntu (WSL)** terminal. Do not use PowerShell, cmd or Git Bash.
Skip this part if `wsl -l -v` already shows Ubuntu, version 2, and `docker version` works in Ubuntu.

1. PowerShell as administrator: `wsl --install -d Ubuntu`. Restart. Open **Ubuntu** and make a user name and password.
2. Install Docker Desktop. **Settings > Resources > WSL integration**: turn on **Ubuntu**. **Apply & restart**.
3. In Ubuntu: `docker version` must print a Client and a Server section.
4. Put this lab in your Ubuntu home folder (`~`). Do not use `/mnt/c/...`. It is slow and breaks file permissions.
   `/mnt/c/...` is your Windows drive. A folder you cloned or unzipped with Windows tools is there. Copy it over:

   ```bash
   cp -r /mnt/c/Users/<your Windows name>/<path to the repo folder> ~/
   cd ~/<repo folder>/lab
   chmod +x *.sh initdb/*.sh
   sed -i 's/\r$//' *.sh initdb/*.sh
   ```

   Or clone it fresh inside Ubuntu: `cd ~ && git clone <repo url>`. The repo is private, so git asks for your GitHub user name and a personal access token as the password.
   Check where you are: `pwd` must start with `/home/`, not `/mnt/`.

### Check your executor

The executor is a small Docker stack on your laptop. It reads your Postgres and sends the results to Beacon.
You install it in an earlier lab. This lab does not install it.

1. Beacon, **Admin**, **Remote Executors**. Find your executor card.
2. The card says **Healthy**. Write down its name. That name is your **agent ID**.
3. On your laptop, `docker ps` lists containers such as `executor-core` and `beacon-executor`.

No card, or not **Healthy**? Stop. Ask your facilitator. The lab cannot work without it.

## The steps

**Do the steps in order. Step 1 comes first.** Nothing works until `./up.sh` has finished. Steps 3 and 4 need the password and the running database from Step 1.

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
| `Postgres is ready.` and a block with the **Postgres password** | Yes. Copy the password to a text file |
| `daily_orders now has 1000 rows` | Yes |

#### Which user and password

There is no default password. `./up.sh` makes a random one for you.

| Item | Value |
|---|---|
| Host and port | `host.docker.internal:5432` in Beacon (the executor uses this). `localhost:5432` from your laptop |
| Database | `labdb` |
| User for this lab | `lab_reader` (read only). Beacon uses this one |
| Password | Printed by `./up.sh`. Copy it. Lost it? In `lab/`: `grep LAB_READER_PASSWORD .lab-state` |
| `lab_admin` | Only for `load-orders.sh`. You never type its password |

#### What `./up.sh` sets up

You do not install Postgres yourself. The script does everything.

| What | Detail |
|---|---|
| Docker image | `postgres:16`. The first run downloads it. Allow a few minutes |
| Container `lab-postgres` | Postgres, port 5432, database `labdb` |
| Two database users | `lab_admin` (full rights, used by the load script) and `lab_reader` (read only, used by Beacon) |
| Passwords | Random. Saved in `lab/.lab-state` on your laptop. The file is not in git |
| Sample tables | `customers`, `products`, `orders`. Not used for the anomaly |

`./load-orders.sh small` then makes the table `daily_orders` with 1,000 rows. `./load-orders.sh big` makes it 10,000 rows.

**Lost the password?** In `lab/`: `grep LAB_READER_PASSWORD .lab-state`

**Look inside Postgres.** In `lab/`, replace `<password>` with the Postgres password:

```bash
docker exec -e PGPASSWORD=<password> lab-postgres psql -h 127.0.0.1 -U lab_reader -d labdb -c "select count(*) from daily_orders"
```

It prints the row count: 1000 now, 10000 after Step 7.

**Reset everything:** `./down.sh`, then `./up.sh <id>`. This makes a new password. Update the secret in Step 3.

### 2. Install the PostgreSQL connector on your executor

Beacon, **Admin**, **Remote Executors**, click your executor card, **Deploy Connector**.
**Connector**: **PostgreSQL**. **Version**: the first one. Click **Deploy**.
Wait until **State** says **Installed**. This takes several minutes. Skip this step if it is already installed.

### 3. Save the password as a secret

You need the password that `./up.sh` printed in Step 1. If you did not run `./up.sh` yet, go back to Step 1.

Beacon, **Data Sources**, **Secrets** tab, **Create secret**.
**Name**: `LAB_PG_PASSWORD`. **Value**: the Postgres password from Step 1. Click **Create**.
Do not use **Register secret**. That one is for an external vault, and this lab has none.

### 4. Add the data source

Postgres must be running (Step 1). Check it: `docker ps --filter name=lab-postgres`. The status must say `healthy`.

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
| **Create secret** says it already exists, or fails with `409` | You deleted a secret with this name a moment ago. Wait a minute. Try again |
| `seed_baseline.py`: "Row count skipped" | You ran it before. The history stays. Go to Step 7 |
| `The token was refused` | Make a new access token with an admin account |
| `verify.py` shows `FAIL` on the anomaly line | Do Steps 7 and 8 in that order. Wait one minute. Run it again |
| `./up.sh` says port 5432 is in use | Another program uses it, or an old `lab-postgres` container is still running. Stop it, or run `./down.sh` in the folder where you started it |
| `FAIL  this folder is on the Windows drive (/mnt/c/...)` | The repo is on your Windows drive. Windows tools put it there | Copy it into your Ubuntu home. Run the command that `preflight.sh` prints, or do step 4 of "Windows only". Then run `./preflight.sh` again |
| `docker: command not found` in Ubuntu | Docker Desktop WSL integration is off. Do step 2 of "Windows only" |

## Clean up

1. **Data Sources**: delete `anomaly-demo-postgres-<id>`.
2. **Secrets** tab: delete `LAB_PG_PASSWORD`.
3. In `lab/`: `./down.sh`. It removes the Postgres container and its data.
4. Delete your access token (**Settings**, **Access Tokens**) and your text file with the password.

The anomaly history of the table stays in the tenant. It is harmless.

## What is in this repo

| Folder | What is in it |
|---|---|
| `anomaly-demo/` | The two guides, `seed_baseline.py`, `verify.py`, the CSV lab files |
| `lab/` | Docker scripts: `up.sh`, `down.sh`, `preflight.sh`, `load-orders.sh` |
