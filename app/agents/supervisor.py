from app.agents.base import Agent
from app.workflow.state import DeliveryState


class SupervisorAgent(Agent):
    """Orchestrates the workflow: validates input, routes to the first
    phase, and reviews the assembled plan before ticket creation."""

    name = "supervisor"

    def __init__(self, auto_create_tickets: bool = True) -> None:
        self.auto_create_tickets = auto_create_tickets

    async def run(self, state: DeliveryState) -> DeliveryState:
        description = (state.get("description") or "").strip()
        if len(description) < 20:
            return {
                "errors": ["Change request description is required (min 20 characters)."],
                "next_agent": "end",
                "completed_phases": ["supervisor"],
            }
        return {"next_agent": "requirements", "completed_phases": ["supervisor"]}

    async def review(self, state: DeliveryState) -> DeliveryState:
        """Fan-in gate after risk + estimation: decide whether to create tickets."""
        if state.get("errors"):
            return {"next_agent": "end", "completed_phases": ["review"]}
        if self.auto_create_tickets and state.get("tasks"):
            return {"next_agent": "jira", "completed_phases": ["review"]}
        return {"next_agent": "end", "completed_phases": ["review"]}
