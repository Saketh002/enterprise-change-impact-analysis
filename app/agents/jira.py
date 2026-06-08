from app.agents.base import Agent
from app.mcp.registry import McpRegistry
from app.schemas import TicketResult
from app.workflow.state import DeliveryState


class JiraAgent(Agent):
    name = "jira"

    def __init__(self, registry: McpRegistry) -> None:
        self.registry = registry

    async def run(self, state: DeliveryState) -> DeliveryState:
        tickets: list[TicketResult] = []
        for task in state.get("tasks", []):
            result = await self.registry.create_ticket(task)
            tickets.append(TicketResult(**result))
        return {"tickets": tickets}

