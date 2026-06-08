from app.agents.base import Agent
from app.schemas import Estimate
from app.workflow.state import DeliveryState


class EstimationAgent(Agent):
    name = "estimation"

    async def run(self, state: DeliveryState) -> DeliveryState:
        system_count = max(1, len(state.get("impacted_systems", [])))
        task_count = max(1, len(state.get("tasks", [])))
        points = min(21, max(3, system_count * 3 + task_count))
        estimates = [
            Estimate(
                story_points=points,
                complexity="high" if points >= 13 else "medium",
                timeline_days=max(5, system_count * 4 + task_count),
                rationale="Estimate is based on impacted systems, delivery task count, and integration risk.",
            )
        ]
        return {"estimates": estimates}

