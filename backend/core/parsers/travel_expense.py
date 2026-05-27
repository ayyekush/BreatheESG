"""Parser for Concur-like corporate travel expense CSV exports."""

from decimal import Decimal

from core.parsers.base import BaseParser, NormalizedActivity, ParseResult
from core.parsers.utils import normalize_header_map, parse_date, parse_decimal, normalize_unit

TRAVEL_ALIASES = {
    "employee": ["Employee Name", "Traveler", "Employee"],
    "trip_id": ["Trip ID", "Report ID", "Expense Report"],
    "expense_type": ["Expense Type", "Category", "Type"],
    "amount": ["Amount", "Transaction Amount", "Expense Amount"],
    "currency": ["Currency", "Currency Code"],
    "distance": ["Distance", "Miles", "Kilometers", "Distance (km)"],
    "distance_unit": ["Distance Unit", "UOM"],
    "departure": ["Departure City", "Origin", "From"],
    "arrival": ["Arrival City", "Destination", "To"],
    "travel_date": ["Transaction Date", "Expense Date", "Travel Date", "Date"],
    "airline": ["Vendor", "Supplier", "Airline"],
}


class TravelExpenseParser(BaseParser):
    source_type = "travel_expense"

    def parse_row(self, row: dict[str, str], row_number: int) -> ParseResult:
        fields = normalize_header_map(row, TRAVEL_ALIASES)
        errors: list[str] = []
        suspicion: list[str] = []

        expense_type = fields.get("expense_type", "").lower()
        travel_date = parse_date(fields.get("travel_date", ""))
        amount = parse_decimal(fields.get("amount", ""))
        distance = parse_decimal(fields.get("distance", ""))
        dist_unit = normalize_unit(fields.get("distance_unit", "") or "km")

        is_flight = "air" in expense_type or "flight" in expense_type
        is_rail = "rail" in expense_type or "train" in expense_type
        is_mileage = "mileage" in expense_type or "car" in expense_type

        qty: Decimal | None = None
        unit = ""
        category = "business_travel"

        if is_mileage and distance is not None:
            qty = distance
            unit = dist_unit or "km"
        elif amount is not None:
            qty = amount
            unit = normalize_unit(fields.get("currency", "") or "EUR")
        else:
            errors.append("Missing distance (mileage) or spend amount")

        if travel_date is None:
            errors.append("Missing travel / expense date")

        route = f"{fields.get('departure', '')} → {fields.get('arrival', '')}".strip(" →")
        if is_flight:
            subcat = "air"
        elif is_rail:
            subcat = "rail"
        elif is_mileage:
            subcat = "road"
        else:
            subcat = "other"
            if not is_mileage and amount and amount > Decimal("10000"):
                suspicion.append("unit_outlier")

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
                unit=unit,
                period_start=travel_date.isoformat() if travel_date else None,
                period_end=travel_date.isoformat() if travel_date else None,
                scope="3",
                category=f"business_travel_{subcat}",
                facility=fields.get("employee", ""),
                plant="",
                description=f"{expense_type.title()} — {route}",
                external_reference=fields.get("trip_id", ""),
            ),
            raw_payload=row,
            suspicious=bool(suspicion),
            suspicion_reasons=suspicion,
        )
