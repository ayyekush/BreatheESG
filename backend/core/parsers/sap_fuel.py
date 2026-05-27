"""SAP-style fuel & procurement flat export (German headers supported)."""

from decimal import Decimal

from core.models import ActivityRecord, DataSource
from core.parsers.base import (
    BaseSourceParser,
    ParsedRow,
    normalize_header_map,
    normalize_unit,
    parse_date,
    parse_decimal,
)


class SapFuelParser(BaseSourceParser):
    source_type = DataSource.SOURCE_SAP_FUEL

    ALIASES = {
        "plant": ["Werk", "Plant", "werk", "plant_id", "Facility"],
        "material": ["Material", "Materialnummer", "material", "Product"],
        "quantity": ["Menge", "Quantity", "Qty", "menge"],
        "unit": ["Einheit", "Unit", "UoM", "einheit"],
        "posting_date": ["Buchungsdatum", "Posting Date", "Date", "datum"],
        "document": ["Belegnummer", "Document", "Doc No"],
        "vendor": ["Lieferant", "Vendor", "Supplier"],
        "category": ["Kostenart", "Category", "Cost Element"],
    }

    def parse_row(self, row: dict[str, str], row_number: int) -> ParsedRow:
        mapped = normalize_header_map(row, self.ALIASES)
        errors: list[str] = []
        parsed = ParsedRow(raw=row, errors=errors)

        qty = parse_decimal(mapped.get("quantity", ""))
        if qty is None:
            errors.append("Missing or invalid quantity (Menge)")
        else:
            parsed.quantity = qty

        unit = normalize_unit(mapped.get("unit", ""))
        if not unit:
            errors.append("Missing unit (Einheit)")
        parsed.unit = unit

        posting = parse_date(mapped.get("posting_date", ""))
        if not posting:
            errors.append("Missing or invalid posting date (Buchungsdatum)")
        else:
            parsed.period_start = posting
            parsed.period_end = posting

        plant = mapped.get("plant", "").strip()
        parsed.facility_plant = plant
        if not plant:
            errors.append("Missing plant/facility (Werk)")

        material = mapped.get("material", "")
        parsed.description = f"{material} — {mapped.get('vendor', '')}".strip(" —")
        parsed.category = mapped.get("category", "") or "stationary_combustion"
        parsed.scope = ActivityRecord.SCOPE_1
        parsed.extra = {
            "document": mapped.get("document", ""),
            "vendor": mapped.get("vendor", ""),
            "material": material,
        }
        return parsed
