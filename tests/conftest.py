"""Shared pytest fixtures."""
from __future__ import annotations

from pathlib import Path

import pytest

RULES_FIXTURES = Path(__file__).parent / "rules" / "fixtures"
PROPS_FIXTURES = Path(__file__).parent / "properties" / "fixtures"


@pytest.fixture
def sample_tsv() -> Path:
    return RULES_FIXTURES / "sample.tsv"


@pytest.fixture
def sample_tabular() -> Path:
    return PROPS_FIXTURES / "sample.tabular"
