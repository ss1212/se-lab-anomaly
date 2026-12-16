#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

STATE=.lab-state
die() { echo "ERROR: $*" >&2; exit 1; }
state_value() { grep "^$1=" "$STATE" | head -n1 | cut -d= -f2-; }

size="${1:-}"
case "$size" in
  small) rows=1000 ;;
  big)   rows=10000 ;;
  *) die "usage: ./load-orders.sh small|big" ;;
esac

[ -f "$STATE" ] || die "Postgres is not set up. Run ./up.sh <id> first"
[ -n "$(docker ps -q --filter 'name=^lab-postgres$' --filter status=running)" ] \
  || die "lab-postgres is not running. Run ./up.sh <id>"

docker exec -i -e PGPASSWORD="$(state_value LAB_ADMIN_PASSWORD)" lab-postgres \
  psql -v ON_ERROR_STOP=1 -h 127.0.0.1 -U lab_admin -d labdb -q <<SQL
SET client_min_messages = warning;
CREATE TABLE IF NOT EXISTS daily_orders (
  id          integer PRIMARY KEY,
  customer_id integer NOT NULL,
  amount      numeric(10, 2) NOT NULL,
  ordered_at  timestamptz NOT NULL DEFAULT now()
);
TRUNCATE daily_orders;
INSERT INTO daily_orders (id, customer_id, amount)
SELECT n, 1 + n % 6, round((5 + (n * 37 % 9500) / 100.0)::numeric, 2)
FROM generate_series(1, ${rows}) AS n;
SQL

count="$(docker exec -e PGPASSWORD="$(state_value LAB_READER_PASSWORD)" lab-postgres \
  psql -h 127.0.0.1 -U lab_reader -d labdb -tAc 'select count(*) from daily_orders')"
echo "daily_orders now has ${count} rows (lab_reader can read it)."
