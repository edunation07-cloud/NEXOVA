"""Hindsight adapter using the official SDK's retain and recall operations."""

import asyncio
import logging
from collections.abc import Callable
from typing import Any

from app.core.config import Settings, get_settings
from app.memory.errors import MemoryServiceError

logger = logging.getLogger("nexova.memory")


async def _close_client(client: Any) -> None:
    close = getattr(client, "close", None)
    if callable(close):
        try:
            await asyncio.to_thread(close)
        except Exception:  # noqa: BLE001 - provider exceptions may contain request details
            logger.warning("Hindsight client cleanup failed")


class HindsightMemoryService:
    """Adapt Hindsight's synchronous SDK to the application's async interface."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client_factory: Callable[..., Any] | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._client_factory = client_factory

    def _client(self) -> Any:
        settings = self._settings
        if not all((settings.hindsight_base_url, settings.hindsight_api_key, settings.hindsight_bank_id)):
            raise MemoryServiceError("Hindsight is not configured")
        factory = self._client_factory
        if factory is None:
            try:
                from hindsight_client import Hindsight
            except ImportError:
                raise MemoryServiceError("Hindsight client dependency is unavailable") from None
            factory = Hindsight
        return factory(base_url=settings.hindsight_base_url, api_key=settings.hindsight_api_key)

    async def remember(
        self,
        *,
        namespace: str,
        content: str,
        metadata: dict[str, str] | None = None,
    ) -> str | None:
        if not namespace.strip() or not content.strip():
            raise ValueError("namespace and content must not be empty")
        client = self._client()
        try:
            result = await asyncio.to_thread(
                client.retain,
                bank_id=self._settings.hindsight_bank_id,
                content=content,
                context=f"NEXOVA namespace: {namespace}",
                metadata=metadata or {},
            )
            if not getattr(result, "success", True):
                raise MemoryServiceError("Hindsight did not confirm memory retention")
            return getattr(result, "operation_id", None)
        except MemoryServiceError:
            raise
        except Exception as exc:  # noqa: BLE001 - SDK exceptions may contain request details or credentials
            logger.warning("Hindsight retain failed (%s)", type(exc).__name__)
            raise MemoryServiceError("Hindsight retain request failed") from None
        finally:
            await _close_client(client)

    async def recall(self, *, namespace: str, query: str, limit: int = 10) -> list[dict[str, object]]:
        if not namespace.strip() or not query.strip():
            raise ValueError("namespace and query must not be empty")
        if limit < 1:
            raise ValueError("limit must be positive")
        client = self._client()
        try:
            result = await asyncio.to_thread(
                client.recall,
                bank_id=self._settings.hindsight_bank_id,
                query=f"{query}\nRelevant NEXOVA namespace: {namespace}",
            )
            return [
                {
                    "id": getattr(item, "id", None),
                    "text": item.text,
                    "type": getattr(item, "type", None),
                    "context": getattr(item, "context", None),
                }
                for item in result.results[:limit]
            ]
        except Exception:  # noqa: BLE001 - SDK exceptions may contain request details or credentials
            raise MemoryServiceError("Hindsight recall request failed") from None
        finally:
            await _close_client(client)
