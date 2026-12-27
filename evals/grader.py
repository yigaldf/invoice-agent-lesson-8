"""Exact grader (#11): checkable facts only — classification, fields, status. No LLM judge for facts."""
from __future__ import annotations

from datetime import date
from decimal import Decimal


def _show(value):
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    if isinstance(value, date):
        return value.isoformat()
    return value


def grade(expect: dict, classification: dict | None, invoice: dict | None, status: str | None) -> list[str]:
    """Returns the failed expectations; an empty list means the case passed."""
    actual = {}
    if classification:
        actual.update(is_invoice=classification.get("is_invoice"), kind=classification.get("kind"))
    if invoice:
        actual.update({k: _show(v) for k, v in invoice.items()})
    if status:
        actual["status"] = status
    failures = []
    for key, want in expect.items():
        got = actual.get(key)
        allowed = want["one_of"] if isinstance(want, dict) and "one_of" in want else [want]
        if got not in allowed:
            failures.append(f"{key}: expected {want!r}, got {got!r}")
    return failures
