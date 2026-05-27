from core.models import DataSource
from core.parsers.sap_fuel import SapFuelParser
from core.parsers.travel import TravelExpenseParser
from core.parsers.utility import UtilityElectricityParser

PARSERS = {
    DataSource.SOURCE_SAP_FUEL: SapFuelParser,
    DataSource.SOURCE_UTILITY: UtilityElectricityParser,
    DataSource.SOURCE_TRAVEL: TravelExpenseParser,
}


def get_parser_for_source(source_type: str):
    cls = PARSERS.get(source_type)
    if not cls:
        raise ValueError(f"No parser for source type: {source_type}")
    return cls()
