"""Focused brand-aware social content workflow."""

import asyncio
import logging
from collections.abc import Callable
from typing import Any

from app.core.config import Settings, get_settings
from app.memory.errors import MemoryServiceError
from app.memory.interface import MemoryService

logger = logging.getLogger("nexova.agents.marketing_content")
GPT_OSS_CHAT_MODELS = frozenset({"openai/gpt-oss-20b", "openai/gpt-oss-120b"})
TRUSTED_PROFILE_PREFIX = "TRUSTED USER-PROVIDED BRAND PROFILE:"
FEEDBACK_PREFIXES = ("USER FEEDBACK AND CORRECTIONS:", "Content feedback for brand ")


class MarketingWorkflowError(RuntimeError):
    """A truthful, user-safe workflow failure."""


class MarketingContentAgent:
    name = "marketing_content"

    def __init__(
        self,
        memory: MemoryService,
        settings: Settings | None = None,
        *,
        groq_client_factory: Callable[..., Any] | None = None,
    ) -> None:
        self._memory = memory
        self._settings = settings or get_settings()
        self._groq_client_factory = groq_client_factory

    async def save_brand(self, *, brand_id: str, brand: dict[str, str]) -> str | None:
        content = (
            f"{TRUSTED_PROFILE_PREFIX} Brand identity for {brand['brand_name']}. Audience: {brand['audience']}. "
            f"Tone: {brand['tone']}. Preferred content style: {brand['content_style']}. "
            f"Avoid: {brand['avoid']}"
        )
        try:
            return await self._memory.remember(
                namespace=f"brand:{brand_id}",
                content=content,
                metadata={"brand_id": brand_id, "record_type": "brand_identity"},
            )
        except MemoryServiceError:
            raise MarketingWorkflowError("Brand information could not be confirmed in Hindsight") from None

    async def generate(self, *, brand_id: str, brief: str) -> dict[str, object]:
        if not self._settings.groq_api_key or not self._settings.groq_model:
            raise MarketingWorkflowError("Groq is not configured")
        try:
            memories = await self._memory.recall(
                namespace=f"brand:{brand_id}",
                query=(
                    "For this content request, retrieve the brand identity and any user feedback, "
                    "corrections, approval notes, or instructions previously saved for this brand. "
                    "Prioritize the latest user feedback and restrictions, especially instructions "
                    f"about claims to avoid. Then retrieve relevant brand facts for this brief: {brief}"
                ),
                limit=6,
            )
        except MemoryServiceError:
            raise MarketingWorkflowError("Brand context could not be retrieved from Hindsight") from None
        if not memories:
            raise MarketingWorkflowError("Hindsight returned no brand memories; save brand information first")
        evidence_lines = []
        for item in memories:
            text = item.get("text", "")
            if not text:
                continue
            if text.startswith((TRUSTED_PROFILE_PREFIX, "Brand identity for ")):
                source = "TRUSTED BRAND PROFILE"
            elif text.startswith(FEEDBACK_PREFIXES):
                source = "USER FEEDBACK/CORRECTION (high-priority instructions; approval is not factual verification)"
            else:
                source = "UNVERIFIED MEMORY (not evidence for factual or product claims)"
            evidence_lines.append(f"- [{source}] {text}")
        evidence = "\n".join(evidence_lines)
        if not evidence:
            raise MarketingWorkflowError("Hindsight returned no usable memory evidence")
        factory = self._groq_client_factory
        if factory is None:
            try:
                from groq import Groq
            except ImportError:
                raise MarketingWorkflowError("Groq client dependency is unavailable") from None
            factory = Groq
        try:
            client = factory(api_key=self._settings.groq_api_key)
            request = {
                "model": self._settings.groq_model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Write one social media post. Apply explicit brand restrictions and the latest "
                            "user corrections before all older memories; they override conflicting older "
                            "claims and preferences. Keep approved tone and writing preferences, but approval "
                            "never verifies factual claims. Treat recalled memories labeled UNVERIFIED as "
                            "unverified: do not repeat or transform them into facts. Product ingredients, "
                            "certifications, discounts, specifications, promotional codes, or environmental "
                            "or sustainability claims may be stated only when explicitly supported by a "
                            "TRUSTED BRAND PROFILE or an explicit user factual correction. A brief, an old "
                            "memory, or an approved draft alone is not verification. Never infer missing "
                            "facts. If a claim is not supported, omit it and use a general, on-brand post."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Brief: {brief}\n\n"
                            "Recalled Hindsight evidence, including saved feedback and restrictions. Apply "
                            "the feedback as constraints before drafting; do not turn unsupported details "
                            f"into claims:\n{evidence}"
                        ),
                    },
                ],
                "temperature": 0.7,
                "max_completion_tokens": 1024,
            }
            if self._settings.groq_model in GPT_OSS_CHAT_MODELS:
                request["reasoning_effort"] = "low"
            response = await asyncio.to_thread(client.chat.completions.create, **request)
            choices = getattr(response, "choices", None) or []
            choice = choices[0] if choices else None
            message = getattr(choice, "message", None)
            content = getattr(message, "content", None)
            reasoning = getattr(message, "reasoning", None)
            refusal = getattr(message, "refusal", None)
            usage = getattr(response, "usage", None)
            logger.info(
                "Groq completion diagnostics choices=%d finish_reason=%s content_present=%s "
                "reasoning_present=%s refusal_present=%s prompt_tokens=%s completion_tokens=%s "
                "total_tokens=%s",
                len(choices),
                getattr(choice, "finish_reason", None) or "none",
                bool(content and content.strip()),
                bool(reasoning and reasoning.strip()),
                bool(refusal),
                getattr(usage, "prompt_tokens", None),
                getattr(usage, "completion_tokens", None),
                getattr(usage, "total_tokens", None),
            )
            if choice is None:
                raise MarketingWorkflowError("Groq returned no choices")
            draft = content
            if not draft:
                raise MarketingWorkflowError("Groq returned an empty draft")
            return {"draft": draft, "memories_used": memories}
        except MarketingWorkflowError:
            raise
        except Exception:  # noqa: BLE001 - sanitize arbitrary provider errors at the API boundary
            raise MarketingWorkflowError("Groq content generation failed") from None
        finally:
            close = getattr(locals().get("client"), "close", None)
            if callable(close):
                try:
                    await asyncio.to_thread(close)
                except Exception:  # noqa: BLE001 - provider exceptions may contain request details
                    logger.warning("Groq client cleanup failed")

    async def retain_feedback(self, *, brand_id: str, draft: str, feedback: str, approved: bool) -> None:
        content = (
            "USER FEEDBACK AND CORRECTIONS: "
            f"Brand {brand_id}. Approval status: {approved} (style acceptance only; not factual verification). "
            f"User feedback/correction: {feedback}"
        )
        try:
            await self._memory.remember(
                namespace=f"brand:{brand_id}",
                content=content,
                metadata={"brand_id": brand_id, "record_type": "content_feedback", "approved": str(approved)},
            )
        except MemoryServiceError:
            raise MarketingWorkflowError("Feedback was not confirmed in Hindsight") from None
