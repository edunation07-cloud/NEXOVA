from typing import Protocol


class MemoryService(Protocol):
    """Provider-neutral contract implemented by configured memory providers."""

    async def remember(self, *, namespace: str, content: str, metadata: dict[str, str] | None = None) -> str | None:
        """Store a memory; return an operation ID when the provider supplies one."""
        ...

    async def recall(self, *, namespace: str, query: str, limit: int = 10) -> list[dict[str, object]]:
        """Retrieve relevant memories in a provider-neutral representation."""
        ...
