"""The same invoice twice is one row (#6). Key = (tax id or normalized supplier name, invoice number)."""
from __future__ import annotations

import re

_QUOTES = "\"'״׳`”“"


def normalize_supplier(name: str) -> str:
    text = name.strip().lower()
    text = "".join(ch for ch in text if ch not in _QUOTES)
    text = re.sub(r"[.,]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def supplier_key(tax_id: str | None, name: str | None) -> str:
    if tax_id:
        return f"tax:{tax_id}"
    return f"name:{normalize_supplier(name or '')}"


def dedup_key(tax_id: str | None, name: str | None, invoice_number: str) -> tuple[str, str]:
    return supplier_key(tax_id, name), invoice_number.strip().upper()
