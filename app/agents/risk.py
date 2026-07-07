from app.agents.base import Agent
from app.llm.client import LLMClient
from app.schemas import Priority, Risk, RiskOutput
from app.workflow.state import DeliveryState

SYSTEM_PROMPT = (
    "You are an enterprise risk officer. Identify technical, security, and "
    "integration risks for this change, each with a severity and a concrete "
    "mitigation. Base severities on the number of impacted systems and the "
    "nature of the change."
)


class RiskAgent(Agent):
    name = "risk"

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm

    async def run(self, state: DeliveryState) -> DeliveryState:
        if self.llm and self.llm.available:
            impacted = "\n".join(
                f"- {s.name}: {s.impact}" for s in state.get("impacted_systems", [])
            )
            output = await self.llm.structured(
                SYSTEM_PROMPT,
                f"Change: {state.get('title', '')}\n{state.get('description', '')}\n\n"
                f"Impacted systems:\n{impacted}",
                RiskOutput,
            )
            if output and output.risks:
                risks = [
                    Risk(
                        category=item.category,
                        severity=item.severity,
                        description=item.description,
                        mitigation=item.mitigation,
                    )
                    for item in output.risks
                ]
                return {"risks": risks, "completed_phases": ["risk"]}
        return {"risks": self._fallback(state), "completed_phases": ["risk"]}

    @staticmethod
    def _fallback(state: DeliveryState) -> list[Risk]:
        system_count = len(state.get("impacted_systems", []))
        return [
            Risk(
                category="integration",
                severity=Priority.high if system_count > 2 else Priority.medium,
                description="Multiple dependent systems may require coordinated release timing.",
                mitigation="Create an integrated release plan with dependency gates and rollback ownership.",
            ),
            Risk(
                category="security",
                severity=Priority.medium,
                description="New or changed data flows may introduce access-control or audit requirements.",
                mitigation="Run security review before implementation stories are marked ready.",
            ),
            Risk(
                category="technical",
                severity=Priority.medium,
                description="API contract changes can break downstream consumers.",
                mitigation="Add contract tests and follow the enterprise API versioning standard.",
            ),
        ]
