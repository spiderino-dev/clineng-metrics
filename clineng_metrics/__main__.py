"""python -m clineng_metrics equipment.csv worklog.csv --start 2026-01-01 --end 2027-01-01"""
import argparse
import csv
import sys
from datetime import date

from .metrics import compute, read_csv


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="clineng_metrics", description="MTBF, MTTR and availability as CSV.")
    p.add_argument("equipment")
    p.add_argument("worklog")
    p.add_argument("--start", type=date.fromisoformat, required=True, help="first day, YYYY-MM-DD")
    p.add_argument("--end", type=date.fromisoformat, required=True, help="day after the last one, YYYY-MM-DD")
    a = p.parse_args(argv)
    try:
        rows = compute(read_csv(a.equipment), read_csv(a.worklog), a.start, a.end)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except KeyError as e:
        print(f"error: missing column {e}", file=sys.stderr)
        return 1
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["id", "name", "failures", "downtime_hours", "mtbf_hours", "mttr_hours", "availability_pct", "missing_downtime"])
    fmt = lambda v, k=1: "" if v is None else f"{v * k:.2f}"
    for m in rows:
        out.writerow([m.id, m.name, m.failures, fmt(m.downtime_hours), fmt(m.mtbf_hours), fmt(m.mttr_hours), fmt(m.availability, 100), m.missing_downtime])
    return 0


if __name__ == "__main__":
    sys.exit(main())
