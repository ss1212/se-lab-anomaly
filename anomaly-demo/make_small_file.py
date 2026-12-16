#!/usr/bin/env python3
"""Makes the small file from the big one: every 10th row, same 33 columns.

  python3 make_small_file.py

Reads  data/na_customer_orders_big.csv    (10,070 rows)
Writes data/na_customer_orders_small.csv  (1,007 rows)
"""

import csv
from pathlib import Path

EVERY = 10


class SmallFileMaker:
    def __init__(self, big_path, small_path):
        self.big_path = big_path
        self.small_path = small_path

    def make(self):
        with open(self.big_path, newline="") as source, open(self.small_path, "w", newline="") as target:
            reader = csv.reader(source)
            writer = csv.writer(target)
            writer.writerow(next(reader))
            kept = 0
            for number, row in enumerate(reader):
                if number % EVERY == 0:
                    writer.writerow(row)
                    kept += 1
        return kept


def main():
    folder = Path(__file__).resolve().parent / "data"
    kept = SmallFileMaker(folder / "na_customer_orders_big.csv", folder / "na_customer_orders_small.csv").make()
    print(f"wrote na_customer_orders_small.csv: {kept} rows")


if __name__ == "__main__":
    main()
