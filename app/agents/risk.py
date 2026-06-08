from app.agents.base import Agent
from app.schemas import Priority, Risk
from app.workflow.state import DeliveryState


class RiskAgent(Agent):
    name = "risk"

    async def run(self, state: DeliveryState) -> DeliveryState:
        risks = [
            Risk(
                category="integration",
                severity=Priority.high if len(state.get("impacted_systems", [])) > 2 else Priority.medium,
                description="Multiple dependent systems may require coordinated release timing.",
                mitigation="Create an integrated release plan with dependency gates and rollback ownership.",
            ),
            Risk(
                category="security",
                severity=Priority.medium,
                description="New or changed data flows may introduce access-control or audit requirements.",
                mitigation="Run security review before implementation stories are marked ready.",
            ),
        ]
        return {"risks": risks}

