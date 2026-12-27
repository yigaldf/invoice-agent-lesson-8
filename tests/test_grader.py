from datetime import date
from decimal import Decimal
from pathlib import Path

from evals.grader import grade
from evals.run_evals import load_cases, main, to_email

ROOT = Path(__file__).resolve().parent.parent


def test_exact_fields_pass():
    inv = {"invoice_number": "88123", "total_amount": Decimal("249.90"), "invoice_date": date(2026, 11, 3)}
    expect = {"is_invoice": True, "invoice_number": "88123", "total_amount": "249.90", "invoice_date": "2026-11-03", "status": "ok"}
    assert grade(expect, {"is_invoice": True, "kind": "invoice"}, inv, "ok") == []


def test_subtotal_instead_of_total_fails():
    failures = grade({"total_amount": "640.00"}, {"is_invoice": True}, {"total_amount": Decimal("542.37")}, "ok")
    assert failures == ["total_amount: expected '640.00', got '542.37'"]


def test_one_of_and_null():
    assert grade({"vat_amount": {"one_of": [None, "0.00"]}}, None, {"vat_amount": None}, None) == []
    assert grade({"vat_amount": {"one_of": [None, "0.00"]}}, None, {"vat_amount": Decimal("0")}, None) == []
    assert grade({"supplier_tax_id": None}, None, {"supplier_tax_id": "123"}, None) != []


def test_misclassification_fails():
    assert grade({"is_invoice": False}, {"is_invoice": True, "kind": "invoice"}, None, None) == ["is_invoice: expected False, got True"]


def test_cases_file_is_well_formed():
    cases = load_cases()
    assert len(cases) >= 10 and len({c["id"] for c in cases}) == len(cases)
    for case in cases:
        assert case["check"] in ("classify", "extract") and case["expect"]
        if case["check"] == "extract":
            assert (ROOT / case["pdf"]).read_bytes().startswith(b"%PDF")
        to_email(case)  # builds without error


def test_runner_skips_without_a_key(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert main(["--runs", "1"]) == 0
    assert "evals skipped" in capsys.readouterr().out
