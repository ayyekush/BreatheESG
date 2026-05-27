"""Concur-like corporate travel expense CSV."""

from core.models import ActivityRecord, DataSource
from core.parsers.base import (
    BaseSourceParser,
    ParsedRow,
    normalize_header_map,
    normalize_unit,
    parse_date,
    parse_decimal,
)


class TravelExpenseParser(BaseSourceParser):
    source_type = DataSource.SOURCE_TRAVEL

    ALIASES = {
        "employee": ["Employee", "Traveler", "Name"],
        "trip_date": ["Trip Date", "Expense Date", "Transaction Date", "Date"],
        "mode": ["Mode", "Transport Type", "Category"],
        "distance": ["Distance", "Miles", "Km", "Distance (mi)"],
        "unit": ["Distance Unit", "Unit"],
        "origin": ["Origin", "From"],
        "destination": ["Destination", "To"],
        "cost": ["Amount", "Cost", "Expense Amount"],
        "department": ["Department", "Cost Center"],
    }

    def parse_row(self, row: dict[str, str], row_number: int) -> ParsedRow:
        mapped = normalize_header_map(row, self.ALIASES)
        errors: list[str] = []
        parsed = ParsedRow(raw=row, errors=errors)

        dist = parse_decimal(mapped.get("distance", ""))
        if dist is None:
            errors.append("Missing or invalid travel distance")
        else:
            parsed.quantity = dist

        unit_raw = mapped.get("unit", "") or "mi"
        parsed.unit = normalize_unit(unit_raw)

        trip = parse_date(mapped.get("trip_date", ""))
        if not trip:
            errors.append("Missing trip / expense date")
        parsed.period_start = trip
        parsed.period_end = trip

        dept = mapped.get("department", "").strip()
        parsed.facility_plant = dept or "corporate"
        parsed.scope = ActivityRecord.SCOPE_3
        mode = (mapped.get("mode", "") or "business_travel").lower()
        parsed.category = f"business_travel_{mode.replace(' ', '_')}"
        parsed.description = (
            f"{mapped.get('origin', '')} → {mapped.get('destination', '')} "
            f"({mapped.get('employee', '')})"
        ).strip()
        parsed.extra = {
            "cost": mapped.get("cost", ""),
            "mode": mapped.get("mode", ""),
        }
        return parsed
