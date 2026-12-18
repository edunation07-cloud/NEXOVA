from app.agents.base import Agent, AgentContext


class AgentOrchestrator:
    """Dispatch tasks to registered specialised agents."""

    def __init__(self, agents: list[Agent]) -> None:
        self._agents = {agent.name: agent for agent in agents}

    async def run(self, agent_name: str, task: str, context: AgentContext):
        agent = self._agents.get(agent_name)
        if agent is None:
            raise LookupError(f"No agent registered with name: {agent_name}")
        return await agent.run(task, context)
