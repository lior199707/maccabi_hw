from __future__ import annotations

from pathlib import Path

import pytest

from app.domain.icd_catalog import IcdCatalog, build_catalog, read_billable_codes
from app.domain.icd_index_parser import parse_index_synonyms
from app.domain.icd_tabular_parser import parse_tabular

FIXTURES = Path(__file__).parent / "fixtures"
TABULAR_FIXTURE = FIXTURES / "tabular_sample.xml"
INDEX_FIXTURE = FIXTURES / "index_sample.xml"
CODES_FIXTURE = FIXTURES / "codes_sample.txt"


@pytest.fixture(scope="session")
def catalog() -> IcdCatalog:
    return build_catalog(
        parse_tabular(TABULAR_FIXTURE),
        parse_index_synonyms(INDEX_FIXTURE),
        read_billable_codes(CODES_FIXTURE),
        max_synonyms_per_code=25,
    )
