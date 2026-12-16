#!/usr/bin/env python3
"""Counts the rows in your file and tells Beacon, as today's reading.

Run it after each ingestion. The ingestion finds the file. This script reports how big it is.

  python3 report_file_size.py --tenant-url https://se1.platform.bmc.com --file ~/anomaly-demo/na_customer_orders.csv --dataset na_customer_orders.csv
"""

import argparse
import time

from anomaly_api import DatasetFinder, open_session
from seed_baseline import BaselinePlan, FileFacts


def read_arguments():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tenant-url", default="")
    parser.add_argument("--file", required=True, help="The csv file the data source reads")
    parser.add_argument("--dataset", default="", help="Dataset name. Asked if left out")
    return parser.parse_args()


def main():
    args = read_arguments()
    facts = FileFacts(args.file)
    client = open_session(args.tenant_url)
    urn = DatasetFinder(client).find(args.dataset.strip() or input("Dataset name: ").strip())
    plan = BaselinePlan(urn, facts, int(time.time() * 1000))
    reading = plan.today()
    outcomes = client.send([reading])
    print(f"Reported {facts.rows} rows for {urn}")
    for item in outcomes:
        print(f"  {item['type']}: {item['outcome']}")
    for check in client.checks(urn):
        print(f"  check {check['type']:<10} status={check['status']} stored={check['storedDays']} open={check['openAnomalyId'] or '-'}")


if __name__ == "__main__":
    main()
