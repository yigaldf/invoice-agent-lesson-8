"""AnthropicModel builds the request the docs describe; the client is a fake, no network, no key."""
import json
from types import SimpleNamespace

from invoice_agent.model import EXTRACT_SCHEMA, AnthropicModel
from tests.fakes import email


class FakeClient:
    def __init__(self, stop_reason="end_turn", payload=None):
        self.requests = []
        self.stop_reason, self.payload = stop_reason, payload or {"is_invoice": True, "kind": "invoice", "reason": "x"}
        self.messages = self

    def create(self, **kwargs):
        self.requests.append(kwargs)
        return SimpleNamespace(stop_reason=self.stop_reason,
                               content=[SimpleNamespace(type="text", text=json.dumps(self.payload))],
                               usage=SimpleNamespace(input_tokens=10, output_tokens=5))


def test_classifier_request_shape():
    client = FakeClient()
    result = AnthropicModel(client).classify(email())
    req = client.requests[0]
    assert req["model"] == "claude-haiku-5-5" and req["output_config"]["effort"] == "low"
    assert req["output_config"]["format"]["type"] == "json_schema"
    assert "temperature" not in req
    assert result.data["is_invoice"] is True and result.input_tokens == 10


def test_extractor_sends_the_pdf_as_a_document_block():
    client = FakeClient(payload={"total_amount": 1})
    AnthropicModel(client).extract(email(), email().attachments[0])
    req = client.requests[0]
    first = req["messages"][0]["content"][0]
    assert req["model"] == "claude-sonnet-5-5" and req["output_config"]["format"]["schema"] is EXTRACT_SCHEMA
    assert first["type"] == "document" and first["source"]["media_type"] == "application/pdf"


def test_refusal_returns_no_data():
    result = AnthropicModel(FakeClient(stop_reason="refusal")).classify(email())
    assert result.data is None and result.stop_reason == "refusal"
