from datetime import date
from decimal import Decimal

from invoice_agent.validate import review_reasons, valid_tax_id

GOOD = dict(supplier_name='נטקום תקשורת בע"מ', supplier_tax_id="514738293", invoice_number="88123",
            invoice_date=date(2026, 11, 3), currency="ILS", total_amount=Decimal("249.90"),
            vat_amount=Decimal("38.12"), confidence={"supplier": 0.98, "date": 0.97, "amount": 0.99})


def test_valid_tax_ids():
    assert valid_tax_id("514738293") and valid_tax_id("515620474")
    assert not valid_tax_id("514738294") and not valid_tax_id("51473829") and not valid_tax_id("abc")


def test_clean_invoice_has_no_reasons():
    assert review_reasons(GOOD) == []


def test_bad_check_digit_goes_to_review():  # spec §7 check 6
    assert review_reasons({**GOOD, "supplier_tax_id": "514738294"}) == ["tax_id_invalid"]


def test_foreign_supplier_without_tax_id_is_fine():
    assert review_reasons({**GOOD, "supplier_tax_id": None, "currency": "USD", "vat_amount": None}) == []


def test_vat_off_by_more_than_one_shekel():  # spec §7 check 7
    assert review_reasons({**GOOD, "vat_amount": Decimal("40.00")}) == ["vat_mismatch"]
    assert review_reasons({**GOOD, "vat_amount": Decimal("38.90")}) == []  # within ₪1


def test_vat_on_a_credit_note_uses_absolute_values():
    assert review_reasons({**GOOD, "total_amount": Decimal("-249.90"), "vat_amount": Decimal("-38.12")}) == []


def test_missing_total_and_low_confidence():  # spec §7 check 5
    reasons = review_reasons({**GOOD, "total_amount": None, "confidence": {"supplier": 0.9, "date": 0.9, "amount": 0.3}})
    assert reasons == ["total_missing", "low_confidence"]
