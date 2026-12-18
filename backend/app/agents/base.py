from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from app.memory.interface import MemoryService


@dataclass(frozen=True)
class AgentContext:
    """Inputs shared with an agent for one task."""

    brand_id: str
    memory: MemoryService


class Agent(ABC):
    """Contract for future specialised agents."""

    name: str

    @abstractmethod
    async def run(self, task: str, context: AgentContext) -> Any:
        """Execute a task and return a domain result."""
        raise NotImplementedError
