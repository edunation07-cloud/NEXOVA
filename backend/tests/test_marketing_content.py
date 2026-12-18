import asyncio
import logging
from types import SimpleNamespace

import pytest

from app.agents.marketing_content import MarketingContentAgent, MarketingWorkflowError
from app.core.config import Settings


class FakeMemory:
    def __init__(self, memories=None):
        self.memories = memories or []
        self.retained = []
        self.queries = []

    async def remember(self, **kwargs):
        self.retained.append(kwargs)
        return "operation-test"

    async def recall(self, **kwargs):
        self.queries.append(kwargs)
        return self.memories


class FakeGroq:
    def __init__(self, *, content="A considered brand post", **kwargs):
        self.api_key = kwargs["api_key"]
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))
        self.request = None
        self.content = content

    def create(self, **kwargs):
        self.request = kwargs
        return SimpleNamespace(
            choices=[SimpleNamespace(
                finish_reason="stop",
                message=SimpleNamespace(content=self.content, reasoning="private reasoning sentinel", refusal=None),
            )],
            usage=SimpleNamespace(prompt_tokens=21, completion_tokens=17, total_tokens=38),
        )


def test_brand_is_sent_to_memory_service():
    memory = FakeMemory()
    agent = MarketingContentAgent(memory)

    asyncio.run(agent.save_brand(brand_id="sample", brand={"brand_name": "North", "audience": "Readers", "tone": "Warm", "content_style": "Stories", "avoid": "Hype"}))

    assert memory.retained[0]["namespace"] == "brand:sample"
    assert memory.retained[0]["content"].startswith("TRUSTED USER-PROVIDED BRAND PROFILE:")
    assert "Avoid: Hype" in memory.retained[0]["content"]


def test_recalled_evidence_is_in_generation_prompt_and_returned(caplog):
    memory = FakeMemory([
        {"text": "Use a warm, practical tone", "id": "mem-1"},
        {"text": "Do not invent product or sustainability claims", "id": "mem-2"},
    ])
    groq = FakeGroq(api_key="hidden")
    agent = MarketingContentAgent(
        memory,
        Settings(groq_api_key="hidden", groq_model="openai/gpt-oss-20b"),
        groq_client_factory=lambda **kwargs: groq,
    )

    caplog.set_level(logging.INFO, logger="nexova.agents.marketing_content")
    result = asyncio.run(agent.generate(brand_id="sample", brief="Announce a launch"))

    assert "Use a warm, practical tone" in groq.request["messages"][1]["content"]
    assert "Do not invent product or sustainability claims" in groq.request["messages"][1]["content"]
    assert "user feedback" in memory.queries[0]["query"]
    assert "restrictions" in memory.queries[0]["query"]
    assert "latest user corrections" in groq.request["messages"][0]["content"]
    for prohibited_claim in (
        "specifications", "certifications", "discounts", "ingredients",
        "promotional codes", "environmental or sustainability claims",
    ):
        assert prohibited_claim in groq.request["messages"][0]["content"]
    assert groq.request["max_completion_tokens"] == 1024
    assert groq.request["reasoning_effort"] == "low"
    assert result["memories_used"] == memory.memories
    assert result["draft"] == "A considered brand post"
    diagnostics = " ".join(record.getMessage() for record in caplog.records)
    assert "choices=1" in diagnostics
    assert "finish_reason=stop" in diagnostics
    assert "content_present=True" in diagnostics
    assert "reasoning_present=True" in diagnostics
    assert "prompt_tokens=21" in diagnostics
    assert "completion_tokens=17" in diagnostics
    assert "total_tokens=38" in diagnostics
    assert "A considered brand post" not in diagnostics
    assert "private reasoning sentinel" not in diagnostics
    assert "hidden" not in diagnostics


def test_feedback_and_restrictions_override_conflicting_unverified_memories():
    memory = FakeMemory([
        {"text": "Old note: EcoGlow has plant-based ingredients and eco-friendly packaging", "id": "old-1"},
        {"text": "USER FEEDBACK AND CORRECTIONS: Do not claim plant-based ingredients or eco packaging.", "id": "new-1"},
        {"text": "TRUSTED USER-PROVIDED BRAND PROFILE: Tone: calm. Avoid: unsupported claims.", "id": "brand-1"},
    ])
    groq = FakeGroq(api_key="hidden")
    agent = MarketingContentAgent(
        memory,
        Settings(groq_api_key="hidden", groq_model="openai/gpt-oss-20b"),
        groq_client_factory=lambda **kwargs: groq,
    )

    asyncio.run(agent.generate(brand_id="ecoglow", brief="Write a product post"))

    prompt = groq.request["messages"][0]["content"] + "\n" + groq.request["messages"][1]["content"]
    assert "latest user corrections" in groq.request["messages"][0]["content"]
    assert "override conflicting older" in groq.request["messages"][0]["content"]
    assert "[UNVERIFIED MEMORY (not evidence for factual or product claims)]" in prompt
    assert "[USER FEEDBACK/CORRECTION (high-priority instructions; approval is not factual verification)]" in prompt
    assert "Do not claim plant-based ingredients or eco packaging" in prompt


def test_feedback_recall_is_requested_and_approval_does_not_validate_draft_facts():
    memory = FakeMemory([{"text": "USER FEEDBACK AND CORRECTIONS: Avoid unverified claims.", "id": "feedback-1"}])
    groq = FakeGroq(api_key="hidden")
    agent = MarketingContentAgent(
        memory,
        Settings(groq_api_key="hidden", groq_model="openai/gpt-oss-20b"),
        groq_client_factory=lambda **kwargs: groq,
    )

    asyncio.run(agent.retain_feedback(
        brand_id="sample", draft="UNVERIFIED DRAFT CLAIM", feedback="Avoid claims", approved=True
    ))
    asyncio.run(agent.generate(brand_id="sample", brief="Write a post"))

    retained = memory.retained[0]["content"]
    assert "Avoid claims" in retained
    assert "UNVERIFIED DRAFT CLAIM" not in retained
    assert "style acceptance only; not factual verification" in retained
    assert "user feedback" in memory.queries[0]["query"].lower()
    assert "restrictions" in memory.queries[0]["query"].lower()
    assert "Avoid unverified claims" in groq.request["messages"][1]["content"]


def test_empty_groq_content_keeps_explicit_empty_draft_error():
    memory = FakeMemory([{"text": "Use a warm, practical tone", "id": "mem-1"}])
    groq = FakeGroq(api_key="hidden", content="")
    agent = MarketingContentAgent(
        memory,
        Settings(groq_api_key="hidden", groq_model="openai/gpt-oss-20b"),
        groq_client_factory=lambda **kwargs: groq,
    )

    with pytest.raises(MarketingWorkflowError, match="empty draft"):
        asyncio.run(agent.generate(brand_id="sample", brief="Announce a launch"))


def test_empty_memory_does_not_generate_generic_content():
    agent = MarketingContentAgent(FakeMemory(), Settings(groq_api_key="hidden", groq_model="test-model"), groq_client_factory=FakeGroq)

    with pytest.raises(MarketingWorkflowError, match="no brand memories"):
        asyncio.run(agent.generate(brand_id="sample", brief="Announce a launch"))


def test_feedback_is_retained_for_later_recall():
    memory = FakeMemory()
    agent = MarketingContentAgent(memory)

    asyncio.run(agent.retain_feedback(brand_id="sample", draft="Draft", feedback="Keep it shorter", approved=True))

    assert memory.retained[0]["metadata"]["record_type"] == "content_feedback"
    assert "Keep it shorter" in memory.retained[0]["content"]
