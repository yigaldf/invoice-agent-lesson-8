"""Deterministic parsing of amounts and dates (#3). Same input, same output — tests, not evals."""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation

CENT = Decimal("0.01")
_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}


def parse_amount(value: object) -> Decimal | None:
    """'₪1,240.00' -> 1240.00, '(84.12)' -> -84.12, 249.9 -> 249.90; None when there is no number."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value)).quantize(CENT)
    text = str(value).strip()
    negative = (text.startswith("(") and text.endswith(")")) or "-" in text
    digits = re.sub(r"[^\d.,]", "", text)
    if not re.search(r"\d", digits):
        return None
    if "," in digits and "." in digits:
        digits = digits.replace(",", "")          # 1,240.00
    elif digits.count(",") == 1 and len(digits.split(",")[1]) == 2:
        digits = digits.replace(",", ".")         # 84,12
    else:
        digits = digits.replace(",", "")          # 1,240
    try:
        amount = Decimal(digits).quantize(CENT)
    except InvalidOperation:
        return None
    return -amount if negative else amount


def parse_date(value: object) -> date | None:
    """ISO, Israeli DD/MM/YYYY (also with . or -), 'Nov 15, 2026' and '15 Nov 2026'. None, never a guess."""
    if value is None:
        return None
    text = str(value).strip()
    try:
        if m := re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text):
            return date(int(m[1]), int(m[2]), int(m[3]))
        if m := re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})", text):
            return date(int(m[3]), int(m[2]), int(m[1]))  # Israeli order: day first
        if m := re.fullmatch(r"([A-Za-z]{3})[a-z]*\.? (\d{1,2}),? (\d{4})", text):
            return date(int(m[3]), _MONTHS[m[1].lower()], int(m[2]))
        if m := re.fullmatch(r"(\d{1,2}) ([A-Za-z]{3})[a-z]*\.? (\d{4})", text):
            return date(int(m[3]), _MONTHS[m[2].lower()], int(m[1]))
    except (ValueError, KeyError):
        return None
    return None
