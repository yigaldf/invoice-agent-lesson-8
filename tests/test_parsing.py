from datetime import date
from decimal import Decimal

import pytest

from invoice_agent.parsing import parse_amount, parse_date


@pytest.mark.parametrize("text,expected", [
    ("₪1,240.00", "1240.00"), ("1,240", "1240.00"), ("84,12", "84.12"), ("$84.12", "84.12"),
    ("(84.12)", "-84.12"), ("-250", "-250.00"), (249.9, "249.90"), (1770, "1770.00"),
])
def test_parse_amount(text, expected):
    assert parse_amount(text) == Decimal(expected)


@pytest.mark.parametrize("text", [None, "", "סה\"כ", "N/A", True])
def test_unparseable_amount_is_none(text):
    assert parse_amount(text) is None


@pytest.mark.parametrize("text,expected", [
    ("03/11/2026", date(2026, 11, 3)), ("3.11.2026", date(2026, 11, 3)), ("2026-11-03", date(2026, 11, 3)),
    ("Nov 15, 2026", date(2026, 11, 15)), ("15 November 2026", date(2026, 11, 15)),
])
def test_parse_date(text, expected):
    assert parse_date(text) == expected


@pytest.mark.parametrize("text", [None, "31/02/2026", "next week", "11/2026"])
def test_bad_date_is_none(text):
    assert parse_date(text) is None
