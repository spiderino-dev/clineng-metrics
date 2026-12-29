# clineng-metrics

Reliability figures for medical equipment, calculated from two CSV files. Python 3.9+, no dependencies.

**Status:** early version.

    python -m clineng_metrics examples/equipment.csv examples/worklog.csv --start 2026-01-01 --end 2027-01-01

| Figure | Definition used here |
|---|---|
| Failure | One work log entry of type `corrective` |
| MTTR | Hours out of use for repairs ÷ failures |
| MTBF | (Observed hours − hours out of use for repairs) ÷ failures |
| Availability | (Observed hours − all hours out of use) ÷ observed hours |

`--end` is the day after the last one counted. A device installed during the period is observed from its install date.

## Read the results with care

- Hours are calendar hours (24 a day), not hours of actual use.
- "Hours out of use" includes waiting for parts, so MTTR here is the time until the device is back, not the working time of the technician.
- Without failures, MTBF is left empty: it cannot be estimated, and it does not mean the device never fails. With only a few failures it is a rough figure.
- If a repair has no hours recorded, the figures that depend on it are left empty instead of assuming zero.
- Hours are attributed to the entry's date, even if the stop began before the period.
- These figures support planning. They do not show that a device is safe to use.

## Input

`equipment.csv` needs `id`; `name`, `install_date` and `status` are optional. `worklog.csv` needs `equipment_id`, `date`, `type` (`preventive`, `corrective`, `inspection`) and `downtime_hours`. Dates are `YYYY-MM-DD`. [medequip-offline](https://github.com/spiderino-dev/medequip-offline) exports both files.

## As a library

```python
from datetime import date
from clineng_metrics import compute, read_csv

for m in compute(read_csv("equipment.csv"), read_csv("worklog.csv"), date(2026, 1, 1), date(2027, 1, 1)):
    print(m.name, m.mtbf_hours, m.mttr_hours, m.availability)
```

## Tests

    python -m unittest discover -s tests -t .

## License

MIT
