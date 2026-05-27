"""Utility portal electricity CSV."""

from core.models import ActivityRecord, DataSource
from core.parsers.base import (
    BaseSourceParser,
    ParsedRow,
    normalize_header_map,
    normalize_unit,
    parse_date,
    parse_decimal,
)


class UtilityElectricityParser(BaseSourceParser):
    source_type = DataSource.SOURCE_UTILITY

    ALIASES = {
        "site": ["Site", "Account", "Meter ID", "Service Address", "Location"],
        "kwh": ["kWh", "Usage (kWh)", "Consumption", "Energy kWh", "Total kWh"],
        "unit": ["Unit", "UOM"],
        "period_start": ["Period Start", "Bill Period Start", "From", "Start Date"],
        "period_end": ["Period End", "Bill Period End", "To", "End Date"],
        "cost": ["Cost", "Amount", "Total"],
    }

    def parse_row(self, row: dict[str, str], row_number: int) -> ParsedRow:
        mapped = normalize_header_map(row, self.ALIASES)
        errors: list[str] = []
        parsed = ParsedRow(raw=row, errors=errors)

        qty = parse_decimal(mapped.get("kwh", ""))
        if qty is None:
            errors.append("Missing or invalid kWh usage")
        else:
            parsed.quantity = qty

        parsed.unit = normalize_unit(mapped.get("unit", "") or "kWh")

        start = parse_date(mapped.get("period_start", ""))
        end = parse_date(mapped.get("period_end", ""))
        if not start:
            errors.append("Missing billing period start")
        if not end:
            errors.append("Missing billing period end")
        parsed.period_start = start
        parsed.period_end = end

        site = mapped.get("site", "").strip()
        parsed.facility_plant = site
        if not site:
            errors.append("Missing site / meter location")

        parsed.scope = ActivityRecord.SCOPE_2
        parsed.category = "purchased_electricity"
        parsed.description = f"Grid electricity — {site}"
        parsed.extra = {"cost": mapped.get("cost", "")}
        return parsed
