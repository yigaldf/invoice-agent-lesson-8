"""The daily run (#7–#9): classify -> extract -> validate -> dedup -> save, inside the limits."""
from __future__ import annotations

from dataclasses import dataclass, field

from .config import Limits
from .dedup import dedup_key
from .limits import BudgetExceeded, DailyBudget, check_attachment
from .model import Email, Model, ModelResult
from .parsing import parse_amount, parse_date
from .validate import review_reasons


@dataclass
class Outcome:
    message_id: str
    decision: str  # saved | needs_review | not_invoice | rejected | duplicate | seen
    reasons: list[str] = field(default_factory=list)
    invoice: dict | None = None


@dataclass
class RunSummary:
    emails_read: int = 0
    saved: int = 0
    needs_review: int = 0
    skipped: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    stopped_reason: str | None = None
    outcomes: list[Outcome] = field(default_factory=list)


def normalize(data: dict) -> dict:
    inv = dict(data)
    inv["total_amount"] = parse_amount(data.get("total_amount"))
    inv["vat_amount"] = parse_amount(data.get("vat_amount"))
    inv["invoice_date"] = parse_date(data.get("invoice_date"))
    if inv.get("doc_type") == "זיכוי" and inv["total_amount"] is not None:
        inv["total_amount"] = -abs(inv["total_amount"])  # a credit note is always negative (spec §7 check 4)
    return inv


def _counted(budget: DailyBudget, result: ModelResult) -> ModelResult:
    budget.record(result.model, result.input_tokens, result.output_tokens)
    return result


def process_email(email: Email, model: Model, store, budget: DailyBudget, limits: Limits) -> Outcome:
    if store.is_seen(email.message_id):
        return Outcome(email.message_id, "seen")

    for att in email.attachments:
        if reason := check_attachment(len(att.data), limits.max_attachment_bytes):
            store.mark_seen(email.message_id, "rejected")
            return Outcome(email.message_id, "rejected", [reason])

    budget.check()
    cls = _counted(budget, model.classify(email))
    if cls.data is None:
        store.mark_seen(email.message_id, "needs_review")
        return Outcome(email.message_id, "needs_review", [f"classifier_{cls.stop_reason}"])
    if not cls.data["is_invoice"]:
        store.mark_seen(email.message_id, "not_invoice")
        return Outcome(email.message_id, "not_invoice", [cls.data["kind"]])

    pdfs = [a for a in email.attachments if a.media_type == "application/pdf"]
    if not pdfs:
        store.mark_seen(email.message_id, "needs_review")
        return Outcome(email.message_id, "needs_review", ["no_pdf_attachment"])

    budget.check()
    ext = _counted(budget, model.extract(email, pdfs[0]))
    if ext.data is None:  # refusal or max_tokens: never guess
        store.mark_seen(email.message_id, "needs_review")
        return Outcome(email.message_id, "needs_review", [f"extractor_{ext.stop_reason}"])

    inv = normalize(ext.data)
    reasons = review_reasons(inv)
    if len(pdfs) > 1:
        reasons.append("more_than_one_pdf")
    key = dedup_key(inv.get("supplier_tax_id"), inv.get("supplier_name"), inv.get("invoice_number") or email.message_id)
    if store.has(key):
        store.mark_seen(email.message_id, "duplicate")
        return Outcome(email.message_id, "duplicate", invoice=inv)

    decision = "needs_review" if reasons else "saved"
    store.save(key, {**inv, "status": "needs_review" if reasons else "ok", "review_reasons": reasons,
                     "extracted_json": ext.data, "source_message_id": email.message_id})
    store.mark_seen(email.message_id, decision)
    return Outcome(email.message_id, decision, reasons, inv)


def run(emails: list[Email], model: Model, store, budget: DailyBudget, limits: Limits) -> RunSummary:
    summary = RunSummary()
    for email in emails[: limits.max_emails_per_run]:
        try:
            outcome = process_email(email, model, store, budget, limits)
        except BudgetExceeded:
            summary.stopped_reason = "daily_budget"  # the rest wait for tomorrow's run
            break
        summary.emails_read += 1
        summary.outcomes.append(outcome)
        if outcome.decision == "saved":
            summary.saved += 1
        elif outcome.decision == "needs_review":
            summary.needs_review += 1
        else:
            summary.skipped += 1
    summary.input_tokens, summary.output_tokens = budget.input_tokens, budget.output_tokens
    summary.cost_usd = round(budget.spent_usd, 6)
    return summary
