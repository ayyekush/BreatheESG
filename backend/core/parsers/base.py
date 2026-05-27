from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from dateutil import parser as date_parser


@dataclass
class ParsedRow:
    raw: dict[str, str]
    quantity: Decimal | None = None
    unit: str = ""
    period_start: date | None = None
    period_end: date | None = None
    scope: str = ""
    category: str = ""
    facility_plant: str = ""
    description: str = ""
    extra: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def read_csv_rows(content: bytes, delimiter: str = ",") -> tuple[list[str], list[dict[str, str]]]:
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if not reader.fieldnames:
        return [], []
    headers = [h.strip() for h in reader.fieldnames if h]
    rows = []
    for i, row in enumerate(reader, start=2):
        cleaned = {k.strip(): (v or "").strip() for k, v in row.items() if k}
        if any(cleaned.values()):
            rows.append(cleaned)
    return headers, rows


def normalize_header_map(row: dict[str, str], aliases: dict[str, list[str]]) -> dict[str, str]:
    """Map row keys to canonical names using case-insensitive alias lists."""
    lower_keys = {k.lower().strip(): k for k in row}
    out: dict[str, str] = {}
    for canonical, names in aliases.items():
        for name in names:
            key = lower_keys.get(name.lower())
            if key is not None:
                out[canonical] = row[key]
                break
    return out


def parse_decimal(value: str) -> Decimal | None:
    if not value:
        return None
    cleaned = value.replace(",", ".").replace(" ", "").strip()
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def parse_date(value: str) -> date | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            from datetime import datetime

            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    try:
        return date_parser.parse(value, dayfirst=True).date()
    except (ValueError, OverflowError):
        return None


def normalize_unit(unit: str) -> str:
    u = unit.strip().lower()
    mapping = {
        "l": "L",
        "liter": "L",
        "litre": "L",
        "litres": "L",
        "liters": "L",
        "kwh": "kWh",
        "kw·h": "kWh",
        "mwh": "MWh",
        "km": "km",
        "mi": "mi",
        "miles": "mi",
        "mile": "mi",
        "kg": "kg",
        "t": "t",
        "ton": "t",
        "tonne": "t",
        "tonnen": "t",
        "stück": "units",
        "stk": "units",
    }
    return mapping.get(u, unit.strip())


class BaseSourceParser:
    source_type: str = ""

    def parse_file(self, content: bytes) -> list[ParsedRow]:
        _, rows = read_csv_rows(content)
        return [self.parse_row(r, i) for i, r in enumerate(rows, start=1)]

    def parse_row(self, row: dict[str, str], row_number: int) -> ParsedRow:
        raise NotImplementedError
