"""Checks that send an extraction to the review queue instead of guessing (#4, #5, spec.md §7 checks 5–7)."""
from __future__ import annotations

from decimal import Decimal

VAT_RATE = Decimal("0.18")
VAT_TOLERANCE = Decimal("1.00")
MIN_CONFIDENCE = 0.8


def valid_tax_id(tax_id: str) -> bool:
    """Israeli ח.פ./ע.מ. check digit: weights 1,2,1,2…, digits of each product summed, total divisible by 10."""
    if not (tax_id.isdigit() and len(tax_id) == 9):
        return False
    total = 0
    for i, ch in enumerate(tax_id):
        product = int(ch) * (1 if i % 2 == 0 else 2)
        total += product if product < 10 else product - 9
    return total % 10 == 0


def review_reasons(inv: dict) -> list[str]:
    """Empty list = ok. Each reason is a short code the dashboard shows next to the field."""
    reasons = []
    for field, code in (("supplier_name", "supplier_missing"), ("invoice_number", "number_missing"),
                        ("invoice_date", "date_missing"), ("total_amount", "total_missing")):
        if inv.get(field) in (None, ""):
            reasons.append(code)
    tax_id = inv.get("supplier_tax_id")
    if tax_id and not valid_tax_id(tax_id):
        reasons.append("tax_id_invalid")
    total, vat = inv.get("total_amount"), inv.get("vat_amount")
    if inv.get("currency") == "ILS" and total is not None and vat:
        expected = (abs(total) - abs(vat)) * VAT_RATE
        if abs(abs(vat) - expected) > VAT_TOLERANCE:
            reasons.append("vat_mismatch")
    confidence = inv.get("confidence") or {}
    if any(score < MIN_CONFIDENCE for score in confidence.values()):
        reasons.append("low_confidence")
    return reasons
