"""The model boundary. Tests use a fake with the same two methods; only AnthropicModel calls the API."""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"
CLASSIFIER_MODEL = "claude-haiku-5-5"
EXTRACTOR_MODEL = "claude-sonnet-5-5"


@dataclass
class Attachment:
    filename: str
    media_type: str
    data: bytes


@dataclass
class Email:
    message_id: str
    subject: str
    from_name: str
    from_email: str
    body: str
    attachments: list[Attachment] = field(default_factory=list)


@dataclass
class ModelResult:
    data: dict | None
    stop_reason: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0


class Model(Protocol):
    def classify(self, email: Email) -> ModelResult: ...
    def extract(self, email: Email, attachment: Attachment) -> ModelResult: ...


def _nullable(schema: dict) -> dict:
    return {"anyOf": [schema, {"type": "null"}]}


CLASSIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "is_invoice": {"type": "boolean"},
        "kind": {"type": "string", "enum": ["invoice", "receipt", "credit_note", "quote", "newsletter",
                                            "reminder_no_document", "other"]},
        "reason": {"type": "string"},
    },
    "required": ["is_invoice", "kind", "reason"],
    "additionalProperties": False,
}

EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "supplier_name": _nullable({"type": "string"}),
        "supplier_tax_id": _nullable({"type": "string"}),
        "doc_type": {"type": "string", "enum": ["חשבונית מס", "חשבונית מס-קבלה", "קבלה", "זיכוי"]},
        "invoice_number": _nullable({"type": "string"}),
        "invoice_date": _nullable({"type": "string"}),
        "currency": {"type": "string", "enum": ["ILS", "USD", "EUR"]},
        "total_amount": _nullable({"type": "number"}),
        "vat_amount": _nullable({"type": "number"}),
        "category": {"type": "string"},
        "confidence": {
            "type": "object",
            "properties": {k: {"type": "number"} for k in ("supplier", "date", "amount")},
            "required": ["supplier", "date", "amount"],
            "additionalProperties": False,
        },
    },
    "required": ["supplier_name", "supplier_tax_id", "doc_type", "invoice_number", "invoice_date",
                 "currency", "total_amount", "vat_amount", "category", "confidence"],
    "additionalProperties": False,
}


def email_header(email: Email) -> str:
    names = ", ".join(a.filename for a in email.attachments) or "(none)"
    return (f"Subject: {email.subject}\nFrom: {email.from_name} <{email.from_email}>\n"
            f"Attachments: {names}\n\n{email.body[:3000]}")


class AnthropicModel:
    """Haiku classifies, Sonnet extracts (architecture.md §4). Needs ANTHROPIC_API_KEY; never used in tests."""

    def __init__(self, client=None) -> None:
        if client is None:
            import anthropic
            client = anthropic.Anthropic(max_retries=4)  # 429/5xx: SDK backs off and retries (architecture.md §8)
        self.client = client
        self.classifier_system = (PROMPTS / "classifier.system.md").read_text(encoding="utf-8")
        self.extractor_system = (PROMPTS / "extractor.system.md").read_text(encoding="utf-8")

    def _call(self, model: str, system: str, content: list, schema: dict, effort: str, max_tokens: int) -> ModelResult:
        response = self.client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": content}],
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        )
        data = None
        if response.stop_reason == "end_turn":
            text = next((b.text for b in response.content if b.type == "text"), None)
            data = json.loads(text) if text else None
        return ModelResult(data=data, stop_reason=response.stop_reason, model=model,
                           input_tokens=response.usage.input_tokens, output_tokens=response.usage.output_tokens)

    def classify(self, email: Email) -> ModelResult:
        content = [{"type": "text", "text": email_header(email)}]
        return self._call(CLASSIFIER_MODEL, self.classifier_system, content, CLASSIFY_SCHEMA, "low", 300)

    def extract(self, email: Email, attachment: Attachment) -> ModelResult:
        content = [
            {"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                            "data": base64.b64encode(attachment.data).decode("ascii")}},
            {"type": "text", "text": email_header(email)},
        ]
        return self._call(EXTRACTOR_MODEL, self.extractor_system, content, EXTRACT_SCHEMA, "medium", 1200)
