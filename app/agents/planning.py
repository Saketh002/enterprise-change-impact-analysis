from app.agents.base import Agent
from app.llm.client import LLMClient
from app.schemas import DeliveryTask, PlanningOutput, TaskType
from app.workflow.state import DeliveryState

SYSTEM_PROMPT = (
    "You are a delivery lead. Break the change into a JIRA-ready backlog: one "
    "epic per impacted system, features/stories under each epic, and concrete "
    "development tasks with acceptance criteria. Use the evidence and impact "
    "analysis provided. Assign each item to the owning team."
)


class PlanningAgent(Agent):
    name = "planning"

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm

    async def run(self, state: DeliveryState) -> DeliveryState:
        if self.llm and self.llm.available:
            context = self._build_context(state)
            output = await self.llm.structured(SYSTEM_PROMPT, context, PlanningOutput)
            if output and output.items:
                return {
                    "tasks": self._link_items(output),
                    "completed_phases": ["planning"],
                }
        return {"tasks": self._fallback(state), "completed_phases": ["planning"]}

    @staticmethod
    def _build_context(state: DeliveryState) -> str:
        lines = [f"Change request: {state.get('title', '')}", state.get("description", ""), ""]
        lines.append("Requirements:")
        lines += [f"- {r.statement}" for r in state.get("requirements", [])]
        lines.append("Impacted systems:")
        lines += [
            f"- {s.name} ({s.system_type}): {s.impact}" for s in state.get("impacted_systems", [])
        ]
        lines.append("Documentation evidence:")
        lines += [f"- {e.title}: {e.snippet}" for e in state.get("evidence", [])[:5]]
        return "\n".join(lines)

    @staticmethod
    def _link_items(output: PlanningOutput) -> list[DeliveryTask]:
        tasks: list[DeliveryTask] = []
        by_title: dict[str, str] = {}
        for item in output.items:
            task = DeliveryTask(
                title=item.title,
                task_type=item.task_type.value,
                owner_team=item.owner_team,
                description=item.description,
                acceptance_criteria=item.acceptance_criteria,
                story_points=item.story_points,
            )
            by_title[item.title] = task.id
            if item.parent_title and item.parent_title in by_title:
                task.parent_id = by_title[item.parent_title]
            tasks.append(task)
        return tasks

    @staticmethod
    def _fallback(state: DeliveryState) -> list[DeliveryTask]:
        tasks: list[DeliveryTask] = []
        for system in state.get("impacted_systems", []):
            epic = DeliveryTask(
                title=f"{system.name}: deliver change impact",
                task_type=TaskType.epic.value,
                owner_team=f"{system.name} platform team",
                description=f"Epic covering all work needed on {system.name}. {system.impact}",
                acceptance_criteria=["All child stories are completed and verified in production."],
            )
            story = DeliveryTask(
                title=f"Assess {system.name} implementation changes",
                task_type=TaskType.story.value,
                parent_id=epic.id,
                owner_team=f"{system.name} platform team",
                description=f"Validate required code, API, data, and configuration changes for {system.name}.",
                acceptance_criteria=[
                    "Impact summary is confirmed by application owner.",
                    "Dependencies and rollout constraints are documented.",
                ],
                story_points=3,
            )
            build = DeliveryTask(
                title=f"Implement and test {system.name} updates",
                task_type=TaskType.task.value,
                parent_id=story.id,
                owner_team=f"{system.name} delivery team",
                description=f"Deliver the changes needed to support: {system.impact}",
                acceptance_criteria=[
                    "Unit and integration tests pass.",
                    "Deployment and rollback steps are documented.",
                ],
                story_points=5,
            )
            tasks += [epic, story, build]

        if not tasks:
            tasks.append(
                DeliveryTask(
                    title="Complete solution discovery",
                    task_type=TaskType.analysis.value,
                    owner_team="enterprise architecture",
                    description="Confirm impacted applications, APIs, databases, and delivery teams.",
                    acceptance_criteria=["Architecture owner signs off on the impact scope."],
                )
            )
        return tasks
