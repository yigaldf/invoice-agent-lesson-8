"""A scripted stand-in for the model: tests are free, fast and identical every run."""
from invoice_agent.model import Attachment, Email, ModelResult

PDF = Attachment("invoice.pdf", "application/pdf", b"%PDF-1.4 demo")


def email(message_id="m1", subject="חשבונית מס 88123", attachments=None, body="מצורפת חשבונית") -> Email:
    return Email(message_id, subject, "נטקום", "billing@netcom-demo.example", body,
                 [PDF] if attachments is None else attachments)


def netcom(**overrides) -> dict:
    data = dict(supplier_name='נטקום תקשורת בע"מ', supplier_tax_id="514738293", doc_type="חשבונית מס",
                invoice_number="88123", invoice_date="2026-11-03", currency="ILS", total_amount=249.90,
                vat_amount=38.12, category="תקשורת", confidence={"supplier": 0.98, "date": 0.97, "amount": 0.99})
    return {**data, **overrides}


class FakeModel:
    def __init__(self, classify=None, extract=None, classify_stop="end_turn", extract_stop="end_turn"):
        self.classify_data = classify if classify is not None else {"is_invoice": True, "kind": "invoice", "reason": "pdf"}
        self.extract_data = extract if extract is not None else netcom()
        self.classify_stop, self.extract_stop = classify_stop, extract_stop
        self.calls = []

    def classify(self, email):
        self.calls.append(("classify", email.message_id))
        data = self.classify_data if self.classify_stop == "end_turn" else None
        return ModelResult(data, self.classify_stop, "claude-haiku-5-5", 1500, 80)

    def extract(self, email, attachment):
        self.calls.append(("extract", email.message_id))
        data = self.extract_data if self.extract_stop == "end_turn" else None
        return ModelResult(data, self.extract_stop, "claude-sonnet-5-5", 5000, 500)
