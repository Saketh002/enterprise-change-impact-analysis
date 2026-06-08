from app.agents.base import Agent
from app.workflow.state import DeliveryState


class SupervisorAgent(Agent):
    name = "supervisor"

    async def run(self, state: DeliveryState) -> DeliveryState:
        if not state.get("description"):
            return {"errors": ["Change request description is required."], "next_agent": "end"}
        return {"next_agent": "requirements"}

