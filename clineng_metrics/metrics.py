"""MTBF, MTTR and availability from an equipment list and a work log."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from typing import Iterable, Mapping, Optional

Row = Mapping[str, str]


@dataclass(frozen=True)
class Metrics:
    id: str
    name: str
    observed_hours: float
    failures: int
    downtime_hours: float
    mtbf_hours: Optional[float]   # None without failures: it cannot be estimated
    mttr_hours: Optional[float]   # None without failures or if a repair has no downtime recorded
    availability: Optional[float]  # 0..1; None if a downtime is missing
    missing_downtime: int         # entries without downtime_hours


def read_csv(path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def device_metrics(equipment: Row, log: Iterable[Row], start: date, end: date) -> Optional[Metrics]:
    """Metrics for one device from start (included) to end (excluded).

    The device is observed from its install date if that is later than start.
    Returns None if it was not installed before end.
    Every "corrective" entry is one failure. Downtime of all work types counts
    against availability; only corrective downtime counts for MTTR and MTBF.
    An entry's downtime is attributed to its date, even if it began earlier.
    """
    if end <= start:
        raise ValueError("end must be after start")
    installed = (equipment.get("install_date") or "").strip()
    first = max(start, date.fromisoformat(installed)) if installed else start
    if first >= end:
        return None
    observed = (end - first).days * 24.0

    failures = missing = missing_repair = 0
    total = repair = 0.0
    for entry in log:
        if entry["equipment_id"] != equipment["id"] or not first <= date.fromisoformat(entry["date"]) < end:
            continue
        corrective = entry["type"] == "corrective"
        failures += corrective
        raw = (entry.get("downtime_hours") or "").strip()
        if not raw:
            missing += 1
            missing_repair += corrective
            continue
        hours = float(raw)
        if not 0 <= hours < float("inf"):
            raise ValueError(f"invalid downtime_hours: {raw}")
        total += hours
        repair += hours * corrective
    if total > observed:
        raise ValueError(f"{equipment['id']}: downtime ({total} h) exceeds the observed time ({observed} h)")

    complete = failures > 0 and not missing_repair
    return Metrics(
        id=equipment["id"], name=equipment.get("name", ""), observed_hours=observed,
        failures=failures, downtime_hours=total,
        mtbf_hours=(observed - repair) / failures if complete else None,
        mttr_hours=repair / failures if complete else None,
        availability=None if missing else (observed - total) / observed,
        missing_downtime=missing,
    )


def compute(equipment: Iterable[Row], log: Iterable[Row], start: date, end: date) -> list[Metrics]:
    """Metrics for every device that is not retired."""
    log = list(log)
    found = (device_metrics(e, log, start, end) for e in equipment if e.get("status") != "retired")
    return [m for m in found if m is not None]
