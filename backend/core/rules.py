"""Suspicious-activity heuristics for analyst review queues."""

from datetime import timedelta
from decimal import Decimal

from core.models import ActivityRecord

# Rough expected bands per unit for demo outlier detection (not emission factors).
UNIT_BANDS: dict[str, tuple[Decimal, Decimal]] = {
    "L": (Decimal("1"), Decimal("50000")),
    "kWh": (Decimal("10"), Decimal("5000000")),
    "MWh": (Decimal("0.01"), Decimal("50000")),
    "mi": (Decimal("1"), Decimal("25000")),
    "km": (Decimal("1"), Decimal("40000")),
    "kg": (Decimal("1"), Decimal("1000000")),
    "t": (Decimal("0.001"), Decimal("10000")),
}


def evaluate_suspicious(activity: ActivityRecord) -> list[str]:
    flags: list[str] = []

    if not activity.facility_plant or activity.facility_plant.lower() in (
        "",
        "unknown",
        "n/a",
    ):
        flags.append("missing_plant")

    if activity.quantity is not None and activity.unit:
        band = UNIT_BANDS.get(activity.unit)
        if band:
            low, high = band
            if activity.quantity < low or activity.quantity > high:
                flags.append("unit_outlier")
        else:
            flags.append("unknown_unit")

    if activity.period_start and activity.period_end:
        gap = (activity.period_end - activity.period_start).days
        if gap > 95:
            flags.append("period_gap")
        if activity.period_end < activity.period_start:
            flags.append("period_invalid")
    elif not activity.period_start:
        flags.append("missing_period")

    if activity.raw_record and activity.raw_record.parse_status == "failed":
        flags.append("parse_failure")

    return flags


def apply_suspicious_flags(activity: ActivityRecord) -> ActivityRecord:
    flags = evaluate_suspicious(activity)
    activity.suspicious_flags = flags
    activity.is_suspicious = bool(flags)
    return activity
