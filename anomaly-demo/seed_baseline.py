#!/usr/bin/env python3
"""Loads 30 days of fake history, so your file has a baseline. Run it BEFORE the first ingestion.

It loads two things for each of the last 30 days:
  - row count: around the row count of your real file (plus or minus 4 percent)
  - freshness: one file update about every 24 hours

Today is left alone. Today comes from your own ingestion and from report_file_size.py.
Freshness can only be loaded while no live update time exists, so do this first.

  python3 seed_baseline.py --tenant-url https://se1.platform.bmc.com --file data/na_customer_orders_small.csv
"""

import argparse
import random
import time

from anomaly_api import open_session

DAY_MS = 86_400_000
HOUR_MS = 3_600_000
MINUTE_MS = 60_000
HISTORY_DAYS = 30
NOISE = 0.04
UPDATE_LAG_MS = 2 * HOUR_MS
UPDATE_JITTER_MS = 20 * MINUTE_MS
LAB_URN = "urn:li:dataset:(urn:li:dataPlatform:file,app/data/files/na_customer_orders.csv,PROD)"


class FileFacts:
    def __init__(self, path):
        with open(path, "rb") as handle:
            data = handle.read()
        self.rows = max(data.count(b"\n") - 1, 0)


class RowFacts:
    def __init__(self, rows):
        self.rows = rows


class BaselinePlan:
    def __init__(self, urn, facts, now_ms, with_volume=True, with_freshness=True):
        self.urn = urn
        self.facts = facts
        self.now_ms = now_ms
        self.with_volume = with_volume
        self.with_freshness = with_freshness

    def platform_and_name(self):
        parts = self.urn[self.urn.find("(") + 1 : self.urn.rfind(")")].split(",")
        return parts[0].rsplit(":", 1)[-1], parts[1]

    def reading(self, row_count, observed_at, source_time_ms=None):
        platform, name = self.platform_and_name()
        body = {"urn": self.urn, "platform": platform, "name": name, "observedAt": observed_at}
        if row_count is not None:
            body["rowCount"] = row_count
        if source_time_ms is not None:
            body["sourceTimeMs"] = source_time_ms
        return body

    def today(self):
        return self.reading(self.facts.rows, self.now_ms)

    def build(self):
        generator = random.Random(self.urn)
        rows = []
        for days_ago in range(HISTORY_DAYS, 0, -1):
            observed_at = self.now_ms - days_ago * DAY_MS
            count = round(self.facts.rows * (1 + generator.uniform(-NOISE, NOISE)))
            jitter = round(generator.uniform(-UPDATE_JITTER_MS, UPDATE_JITTER_MS))
            source_time = observed_at - UPDATE_LAG_MS + jitter if self.with_freshness else None
            rows.append(self.reading(count if self.with_volume else None, observed_at, source_time))
        return rows

    def first_source_time(self):
        rows = self.build()
        return rows[0].get("sourceTimeMs")


class Readiness:
    """Which series can still take history. Existing history cannot be replaced."""

    def __init__(self, checks):
        self.checks = checks

    def volume(self):
        return not any(c.get("type") == "ROW_COUNT" and c.get("storedDays", 0) > 1 for c in self.checks)

    def freshness(self, first_source_time):
        for check in self.checks:
            if check.get("type") == "FRESHNESS":
                last = check.get("lastSourceMs")
                if last is not None and last >= first_source_time:
                    return False
        return True


def read_arguments():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tenant-url", default="")
    parser.add_argument("--file", default="", help="The small csv file you will ingest")
    parser.add_argument("--rows", type=int, default=0, help="Use this row count instead of a file (for a database table)")
    parser.add_argument("--urn", default=LAB_URN, help="Dataset URN. The default fits the lab recipe")
    parser.add_argument("--no-volume", action="store_true", help="Skip the row count history")
    parser.add_argument("--no-freshness", action="store_true", help="Skip the freshness history")
    parser.add_argument("--yes", action="store_true")
    return parser.parse_args()


def main():
    args = read_arguments()
    if not args.file and not args.rows:
        raise SystemExit("Give --file <csv> or --rows <number>.")
    facts = RowFacts(args.rows) if args.rows else FileFacts(args.file)
    client = open_session(args.tenant_url)
    now_ms = int(time.time() * 1000)
    wanted = BaselinePlan(args.urn, facts, now_ms, not args.no_volume, not args.no_freshness)
    ready = Readiness(client.checks(args.urn))
    volume = wanted.with_volume and ready.volume()
    freshness = wanted.with_freshness and ready.freshness(BaselinePlan(args.urn, facts, now_ms).first_source_time())
    if wanted.with_volume and not volume:
        print("Row count skipped: this dataset already has history.")
    if wanted.with_freshness and not freshness:
        print("Freshness skipped: the dataset already has a live update time. Seed before the first ingestion.")
    if not volume and not freshness:
        raise SystemExit("Nothing to load.")
    plan = BaselinePlan(args.urn, facts, now_ms, volume, freshness)
    kinds = " and ".join(name for name, on in (("row counts", volume), ("update times", freshness)) if on)
    print(f"\nDataset: {args.urn}\nRows: {facts.rows}\nThis loads {HISTORY_DAYS} days of FAKE {kinds}. It cannot be undone.")
    if not args.yes and input("Type yes to go on: ").strip().lower() != "yes":
        raise SystemExit("Stopped. Nothing was sent.")
    outcomes = client.send(plan.build())
    print(f"Sent {len(outcomes)} readings.")
    for check in client.checks(args.urn):
        print(f"  {check['type']:<10} status={check['status']} stored={check['storedDays']} band=[{check['low']}, {check['high']}]")


if __name__ == "__main__":
    main()
