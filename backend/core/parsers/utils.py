import csv
import io
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from dateutil import parser as date_parser


def read_csv_rows(content: bytes, delimiter: str | None = None) -> list[dict[str, str]]:
    text = content.decode("utf-8-sig")
    sample = text[:2048]
    if delimiter is None:
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
            delimiter = dialect.delimiter
        except csv.Error:
            delimiter = ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    rows = []
    for row in reader:
        cleaned = {k.strip(): (v.strip() if v else "") for k, v in row.items() if k}
        rows.append(cleaned)
    return rows


def normalize_header_map(row: dict[str, str], aliases: dict[str, list[str]]) -> dict[str, str]:
    """Map row keys to canonical field names using case-insensitive aliases."""
    lower_keys = {k.lower().strip(): k for k in row}
    canonical: dict[str, str] = {}
    for field, names in aliases.items():
        for name in names:
            key = lower_keys.get(name.lower())
            if key is not None:
                canonical[field] = row[key]
                break
    return canonical


def parse_decimal(value: str) -> Decimal | None:
    if not value:
        return None
    cleaned = value.replace(" ", "").replace(",", ".")
    cleaned = re.sub(r"[^\d.\-]", "", cleaned)
    if not cleaned:
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def parse_date(value: str) -> date | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%m/%d/%Y", "%Y%m%d"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    try:
        return date_parser.parse(value, dayfirst=True).date()
    except (ValueError, OverflowError):
        return None


def normalize_unit(unit: str) -> str:
    if not unit:
        return ""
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
        "kg": "kg",
        "t": "t",
        "ton": "t",
        "tonne": "t",
        "km": "km",
        "mi": "mi",
        "miles": "mi",
        "eur": "EUR",
        "usd": "USD",
        "gbp": "GBP",
    }
    return mapping.get(u, unit.strip())
