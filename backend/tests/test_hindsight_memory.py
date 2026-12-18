import asyncio
from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.memory.errors import MemoryServiceError
from app.memory.hindsight import HindsightMemoryService


class FakeHindsight:
    def __init__(self, **kwargs):
        self.options = kwargs
        self.retained = []
        self.queries = []
        self.closed = False

    def retain(self, **kwargs):
        self.retained.append(kwargs)
        return SimpleNamespace(success=True, operation_id="operation-test")

    def recall(self, **kwargs):
        raise AssertionError(f"Use the strict recall mock instead of unsupported kwargs: {sorted(kwargs)}")

    def close(self):
        self.closed = True


def test_retain_uses_configured_bank_and_namespace_context():
    client = FakeHindsight()
    service = HindsightMemoryService(
        Settings(hindsight_base_url="https://memory.invalid", hindsight_api_key="hidden", hindsight_bank_id="nexova-demo"),
        client_factory=lambda **kwargs: client,
    )

    result = asyncio.run(service.remember(namespace="brand:sample", content="Brand voice is warm"))

    assert result == "operation-test"
    assert client.retained[0]["bank_id"] == "nexova-demo"
    assert client.retained[0]["context"] == "NEXOVA namespace: brand:sample"
    assert client.closed


def test_recall_returns_actual_sdk_evidence_and_applies_limit():
    class StrictRecallClient(FakeHindsight):
        def recall(self, *, bank_id, query, max_tokens=4096):
            self.queries.append({"bank_id": bank_id, "query": query, "max_tokens": max_tokens})
            return SimpleNamespace(results=[
                SimpleNamespace(id=f"memory-{index}", text=f"Brand memory {index}", type="observation", context="brand")
                for index in range(3)
            ])

    client = StrictRecallClient()
    service = HindsightMemoryService(
        Settings(hindsight_base_url="https://memory.invalid", hindsight_api_key="hidden", hindsight_bank_id="nexova-demo"),
        client_factory=lambda **kwargs: client,
    )

    evidence = asyncio.run(service.recall(namespace="brand:sample", query="voice", limit=2))

    assert len(evidence) == 2
    assert evidence[0]["text"] == "Brand memory 0"
    assert "limit" not in client.queries[0]
    assert "brand:sample" in client.queries[0]["query"]


def test_missing_configuration_fails_without_claiming_retention(monkeypatch):
    for key in ("HINDSIGHT_BASE_URL", "HINDSIGHT_API_KEY", "HINDSIGHT_BANK_ID"):
        monkeypatch.delenv(key, raising=False)
    service = HindsightMemoryService(Settings(_env_file=None))

    with pytest.raises(MemoryServiceError, match="not configured"):
        asyncio.run(service.remember(namespace="brand:sample", content="Brand details"))
