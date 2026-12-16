#!/usr/bin/env python3
"""Prints PASS or FAIL for each step of the demo."""

import argparse

from anomaly_api import DatasetFinder, open_session


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant-url", default="")
    parser.add_argument("--dataset", default="")
    args = parser.parse_args()
    client = open_session(args.tenant_url)
    urn = DatasetFinder(client).find(args.dataset.strip() or input("Dataset name: ").strip())
    rows = [c for c in client.checks(urn) if c.get("type") == "ROW_COUNT"]
    events = client.events(urn)
    kinds = [e["kind"] for e in events]
    steps = [
        ("row count is profiled", bool(rows)),
        ("baseline is loaded (7+ days)", bool(rows) and rows[0].get("storedDays", 0) >= 7),
        ("anomaly is open", bool(rows) and bool(rows[0].get("openAnomalyId"))),
        ("an OPEN event was recorded", "OPEN" in kinds),
    ]
    for name, ok in steps:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    raise SystemExit(0 if all(ok for _, ok in steps) else 1)


if __name__ == "__main__":
    main()
