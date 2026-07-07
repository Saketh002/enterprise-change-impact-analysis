import re

from app.agents.base import Agent
from app.llm.client import LLMClient
from app.schemas import Requirement, RequirementAnalysisOutput
from app.workflow.state import DeliveryState

SYSTEM_PROMPT = (
    "You are a senior business analyst in a large enterprise. Extract atomic, "
    "testable requirements from the change request, plus the assumptions you "
    "are making and the organizational/technical dependencies involved."
)


class RequirementAnalysisAgent(Agent):
    name = "requirements"

    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm

    async def run(self, state: DeliveryState) -> DeliveryState:
        title = state.get("title", "")
        description = state.get("description", "")

        if self.llm and self.llm.available:
            output = await self.llm.structured(
                SYSTEM_PROMPT,
                f"Change request: {title}\n\n{description}",
                RequirementAnalysisOutput,
            )
            if output and output.requirements:
                return {
                    "requirements": [
                        Requirement(statement=item.statement, rationale=item.rationale)
                        for item in output.requirements
                    ],
                    "assumptions": output.assumptions,
                    "dependencies": output.dependencies,
                    "completed_phases": ["requirements"],
                }

        return {**self._fallback(description), "completed_phases": ["requirements"]}

    @staticmethod
    def _fallback(description: str) -> dict:
        candidates = [part.strip(" .") for part in re.split(r"[.;\n]", description) if len(part.strip()) > 12]
        requirements = [
            Requirement(statement=item, rationale="Extracted from the submitted change request.")
            for item in candidates[:8]
        ] or [Requirement(statement=description, rationale="Original request preserved as a requirement.")]
        return {
            "requirements": requirements,
            "assumptions": [
                "Enterprise source systems have current architecture documentation available.",
                "JIRA projects and issue type mappings are configured through MCP.",
            ],
            "dependencies": [
                "Architecture repository",
                "Service catalog",
                "JIRA workflow configuration",
            ],
        }
