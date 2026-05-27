"""Parser for utility portal electricity CSV exports."""

from decimal import Decimal

from core.parsers.base import BaseParser, NormalizedActivity, ParseResult
from core.parsers.utils import normalize_header_map, parse_date, parse_decimal, normalize_unit

UTILITY_ALIASES = {
    "account": ["Account Number", "Account ID", "Meter Account"],
    "meter": ["Meter ID", "Meter Number", "MPAN", "Service Point"],
    "site": ["Site Name", "Facility", "Building", "Location"],
    "usage": ["Usage (kWh)", "Consumption", "kWh", "Energy (kWh)", "Total kWh"],
    "unit": ["Unit", "UOM"],
    "period_start": ["Billing Period Start", "Period Start", "Start Date", "From"],
    "period_end": ["Billing Period End", "Period End", "End Date", "To"],
    "invoice": ["Invoice Number", "Bill ID", "Statement ID"],
}


class UtilityElectricityParser(BaseParser):
    source_type = "utility_electricity"

    def parse_row(self, row: dict[str, str], row_number: int) -> ParseResult:
        fields = normalize_header_map(row, UTILITY_ALIASES)
        errors: list[str] = []
        suspicion: list[str] = []

        qty = parse_decimal(fields.get("usage", ""))
        unit = normalize_unit(fields.get("unit", "") or "kWh")
        start = parse_date(fields.get("period_start", ""))
        end = parse_date(fields.get("period_end", ""))
        site = fields.get("site", "").strip()

        if qty is None:
            errors.append("Missing or invalid electricity usage (kWh)")
        if start is None:
            errors.append("Missing billing period start")
        if end is None:
            errors.append("Missing billing period end")

        if start and end and end < start:
            errors.append("Period end before period start")

        if start and end and (end - start).days > 95:
            suspicion.append("period_gap")

        if qty is not None and qty > Decimal("5000000"):
            suspicion.append("unit_outlier")

        if not site:
            suspicion.append("missing_plant")

        if errors:
            return ParseResult(
                ok=False,
                errors=errors,
                raw_payload=row,
                suspicious=bool(suspicion),
                suspicion_reasons=suspicion,
            )

        return ParseResult(
            ok=True,
            normalized=NormalizedActivity(
                quantity=qty,
                unit=unit or "kWh",
                period_start=start.isoformat() if start else None,
                period_end=end.isoformat() if end else None,
                scope="2",
                category="purchased_electricity",
                facility=site,
                plant=fields.get("meter", ""),
                description=f"Grid electricity — {fields.get('account', '')}",
                external_reference=fields.get("invoice", ""),
            ),
            raw_payload=row,
            suspicious=bool(suspicion),
            suspicion_reasons=suspicion,
        )
