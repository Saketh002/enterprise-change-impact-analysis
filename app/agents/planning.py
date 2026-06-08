from app.agents.base import Agent
from app.schemas import DeliveryTask
from app.workflow.state import DeliveryState


class PlanningAgent(Agent):
    name = "planning"

    async def run(self, state: DeliveryState) -> DeliveryState:
        tasks: list[DeliveryTask] = []
        for system in state.get("impacted_systems", []):
            tasks.extend(
                [
                    DeliveryTask(
                        title=f"Assess {system.name} implementation changes",
                        task_type="analysis",
                        owner_team=f"{system.name} platform team",
                        description=f"Validate required code, API, data, and configuration changes for {system.name}.",
                        acceptance_criteria=[
                            "Impact summary is confirmed by application owner.",
                            "Dependencies and rollout constraints are documented.",
                        ],
                    ),
                    DeliveryTask(
                        title=f"Implement and test {system.name} updates",
                        task_type="delivery",
                        owner_team=f"{system.name} delivery team",
                        description=f"Deliver the changes needed to support: {system.impact}",
                        acceptance_criteria=[
                            "Unit and integration tests pass.",
                            "Deployment and rollback steps are documented.",
                        ],
                    ),
                ]
            )

        if not tasks:
            tasks.append(
                DeliveryTask(
                    title="Complete solution discovery",
                    task_type="analysis",
                    owner_team="enterprise architecture",
                    description="Confirm impacted applications, APIs, databases, and delivery teams.",
                    acceptance_criteria=["Architecture owner signs off on the impact scope."],
                )
            )
        return {"tasks": tasks}

