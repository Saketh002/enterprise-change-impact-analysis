from uuid import uuid4

from langgraph.checkpoint.memory import MemorySaver

from app.agents.estimation import EstimationAgent
from app.agents.impact import ImpactAnalysisAgent
from app.agents.jira import JiraAgent
from app.agents.planning import PlanningAgent
from app.agents.requirements import RequirementAnalysisAgent
from app.agents.retrieval import DocumentationRetrievalAgent
from app.agents.risk import RiskAgent
from app.agents.supervisor import SupervisorAgent
from app.core.config import settings
from app.mcp.registry import McpRegistry
from app.schemas import ChangeRequest, DeliveryPlan
from app.workflow.graph import build_delivery_graph


class DeliveryPlanningService:
    def __init__(self) -> None:
        registry = McpRegistry(settings=settings, offline_mode=True)
        self.graph = build_delivery_graph(
            supervisor=SupervisorAgent(),
            requirement_agent=RequirementAnalysisAgent(),
            documentation_agent=DocumentationRetrievalAgent(registry),
            impact_agent=ImpactAnalysisAgent(registry),
            planning_agent=PlanningAgent(),
            risk_agent=RiskAgent(),
            estimation_agent=EstimationAgent(),
            jira_agent=JiraAgent(registry),
            checkpointer=MemorySaver(),
        )

    async def analyze(self, request: ChangeRequest) -> DeliveryPlan:
        run_id = f"RUN-{uuid4().hex[:10].upper()}"
        initial_state = {
            "run_id": run_id,
            "title": request.title,
            "description": request.description,
            "priority": request.priority.value,
        }
        result = await self.graph.ainvoke(
            initial_state,
            config={"configurable": {"thread_id": run_id}},
        )
        return DeliveryPlan(
            run_id=run_id,
            requirements=result.get("requirements", []),
            assumptions=result.get("assumptions", []),
            dependencies=result.get("dependencies", []),
            evidence=result.get("evidence", []),
            impacted_systems=result.get("impacted_systems", []),
            tasks=result.get("tasks", []),
            estimates=result.get("estimates", []),
            risks=result.get("risks", []),
            tickets=result.get("tickets", []),
        )

