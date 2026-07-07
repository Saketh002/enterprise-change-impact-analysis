from app.agents.base import Agent
from app.llm.client import LLMClient
from app.schemas import Estimate, EstimationOutput
from app.workflow.state import DeliveryState

SYSTEM_PROMPT = (
    "You are an experienced delivery estimator. Produce an overall estimate "
    "(fibonacci story points capped at 21, complexity low/medium/high, and a "
    "timeline in working days) for this change, with a short rationale."
)


class EstimationAgent(Agent):
    name = "estimation"

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm

    async def run(self, state: DeliveryState) -> DeliveryState:
        if self.llm and self.llm.available:
            backlog = "\n".join(
                f"- [{task.task_type}] {task.title}" for task in state.get("tasks", [])
            )
            output = await self.llm.structured(
                SYSTEM_PROMPT,
                f"Change: {state.get('title', '')}\n"
                f"Impacted systems: {len(state.get('impacted_systems', []))}\n"
                f"Backlog:\n{backlog}",
                EstimationOutput,
            )
            if output:
                estimate = Estimate(
                    scope="overall",
                    story_points=min(21, output.story_points),
                    complexity=output.complexity,
                    timeline_days=output.timeline_days,
                    rationale=output.rationale,
                )
                return {"estimates": [estimate], "completed_phases": ["estimation"]}
        return {"estimates": [self._fallback(state)], "completed_phases": ["estimation"]}

    @staticmethod
    def _fallback(state: DeliveryState) -> Estimate:
        system_count = max(1, len(state.get("impacted_systems", [])))
        task_count = max(1, len(state.get("tasks", [])))
        points = min(21, max(3, system_count * 3 + task_count))
        return Estimate(
            scope="overall",
            story_points=points,
            complexity="high" if points >= 13 else "medium",
            timeline_days=max(5, system_count * 4 + task_count),
            rationale="Estimate is based on impacted systems, delivery task count, and integration risk.",
        )
