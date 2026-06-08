import re

from app.agents.base import Agent
from app.schemas import Requirement
from app.workflow.state import DeliveryState


class RequirementAnalysisAgent(Agent):
    name = "requirements"

    async def run(self, state: DeliveryState) -> DeliveryState:
        description = state.get("description", "")
        candidates = [part.strip(" .") for part in re.split(r"[.;\n]", description) if len(part.strip()) > 12]
        requirements = [
            Requirement(statement=item, rationale="Extracted from the submitted change request.")
            for item in candidates[:8]
        ]
        if not requirements:
            requirements = [Requirement(statement=description, rationale="Original request preserved as a requirement.")]

        assumptions = [
            "Enterprise source systems have current architecture documentation available.",
            "JIRA projects and issue type mappings are configured through MCP.",
        ]
        dependencies = ["Architecture repository", "Service catalog", "JIRA workflow configuration"]
        return {"requirements": requirements, "assumptions": assumptions, "dependencies": dependencies}

