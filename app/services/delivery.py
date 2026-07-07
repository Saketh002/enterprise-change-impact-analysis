"""Delivery-planning service: builds the agent graph and owns run lifecycle."""
import asyncio
import logging
from uuid import uuid4

from app.agents.estimation import EstimationAgent
from app.agents.impact import ImpactAnalysisAgent
from app.agents.jira import JiraAgent
from app.agents.planning import PlanningAgent
from app.agents.requirements import RequirementAnalysisAgent
from app.agents.retrieval import DocumentationRetrievalAgent
from app.agents.risk import RiskAgent
from app.agents.supervisor import SupervisorAgent
from app.core.config import Settings
from app.llm.client import LLMClient
from app.mcp.registry import McpRegistry
from app.schemas import ChangeRequest, DeliveryPlan, RunRecord, RunStatus
from app.workflow.graph import build_delivery_graph

logger = logging.getLogger(__name__)


class DeliveryPlanningService:
    def __init__(self, settings: Settings, checkpointer, run_store) -> None:
        self.settings = settings
        self.run_store = run_store
        self.llm = LLMClient(settings)
        self.registry = McpRegistry(settings)
        self.graph = build_delivery_graph(
            supervisor=SupervisorAgent(auto_create_tickets=settings.auto_create_tickets),
            requirement_agent=RequirementAnalysisAgent(self.llm),
            documentation_agent=DocumentationRetrievalAgent(self.registry),
            impact_agent=ImpactAnalysisAgent(self.registry),
            planning_agent=PlanningAgent(self.llm),
            risk_agent=RiskAgent(self.llm),
            estimation_agent=EstimationAgent(self.llm),
            jira_agent=JiraAgent(self.registry),
            checkpointer=checkpointer,
            retry_attempts=settings.node_retry_attempts,
        )
        self._background: set[asyncio.Task] = set()

    # -- Synchronous analysis (blocks until the plan is ready) ---------------
    async def analyze(self, request: ChangeRequest) -> DeliveryPlan:
        run_id = self._new_run_id()
        await self.run_store.create(RunRecord(run_id=run_id, title=request.title, status=RunStatus.running))
        try:
            plan = await self._execute(run_id, request)
        except Exception as error:  # noqa: BLE001
            await self.run_store.update(run_id, RunStatus.failed, error=str(error))
            raise
        await self.run_store.update(run_id, RunStatus.completed, plan=plan)
        return plan

    # -- Asynchronous submission (returns immediately with a run id) --------
    async def submit(self, request: ChangeRequest) -> str:
        run_id = self._new_run_id()
        await self.run_store.create(RunRecord(run_id=run_id, title=request.title, status=RunStatus.pending))
        task = asyncio.create_task(self._run_background(run_id, request))
        self._background.add(task)
        task.add_done_callback(self._background.discard)
        return run_id

    async def _run_background(self, run_id: str, request: ChangeRequest) -> None:
        await self.run_store.update(run_id, RunStatus.running)
        try:
            plan = await self._execute(run_id, request)
        except Exception as error:  # noqa: BLE001
            logger.exception("Run %s failed", run_id)
            await self.run_store.update(run_id, RunStatus.failed, error=str(error))
            return
        await self.run_store.update(run_id, RunStatus.completed, plan=plan)

    async def _execute(self, run_id: str, request: ChangeRequest) -> DeliveryPlan:
        initial_state = {
            "run_id": run_id,
            "title": request.title,
            "description": request.description,
            "priority": request.priority.value,
        }
        result = await self.graph.ainvoke(
            initial_state,
            config={
                "configurable": {
                    "thread_id": run_id,
                    "checkpoint_ns": self.settings.checkpoint_namespace,
                }
            },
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
            errors=result.get("errors", []),
        )

    @staticmethod
    def _new_run_id() -> str:
        return f"RUN-{uuid4().hex[:10].upper()}"
