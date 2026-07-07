import pytest
from langgraph.checkpoint.memory import MemorySaver

from app.core.config import settings
from app.db.runs import InMemoryRunStore
from app.schemas import ChangeRequest, RunStatus
from app.services.delivery import DeliveryPlanningService


@pytest.fixture
def service() -> DeliveryPlanningService:
    store = InMemoryRunStore()
    return DeliveryPlanningService(settings, checkpointer=MemorySaver(), run_store=store)


CHANGE = ChangeRequest(
    title="Introduce usage-based billing",
    description=(
        "Customers should be billed based on monthly usage. Update invoice "
        "generation, expose usage data in the customer portal, and feed "
        "analytics reporting for finance."
    ),
)


@pytest.mark.asyncio
async def test_end_to_end_workflow_produces_full_plan(service: DeliveryPlanningService) -> None:
    plan = await service.analyze(CHANGE)

    assert plan.requirements
    assert plan.evidence, "documentation retrieval (RAG) must produce evidence"
    assert plan.impacted_systems
    assert plan.tasks
    assert plan.estimates and plan.risks
    assert plan.tickets, "jira agent must create tickets through MCP layer"
    assert not plan.errors


@pytest.mark.asyncio
async def test_parallel_branches_both_complete(service: DeliveryPlanningService) -> None:
    result = await service.graph.ainvoke(
        {"run_id": "RUN-TEST", "title": CHANGE.title, "description": CHANGE.description},
        config={"configurable": {"thread_id": "RUN-TEST"}},
    )
    phases = result["completed_phases"]
    for phase in ["supervisor", "requirements", "documentation", "impact",
                  "planning", "risk", "estimation", "review", "jira"]:
        assert phase in phases, f"phase {phase} did not run"


@pytest.mark.asyncio
async def test_tickets_preserve_epic_hierarchy(service: DeliveryPlanningService) -> None:
    plan = await service.analyze(CHANGE)

    epics = {t.id for t in plan.tasks if t.task_type == "epic"}
    linked = [ticket for ticket in plan.tickets if ticket.linked_to]
    assert epics and linked, "child tickets must be linked to their epics"


@pytest.mark.asyncio
async def test_invalid_request_short_circuits(service: DeliveryPlanningService) -> None:
    result = await service.graph.ainvoke(
        {"run_id": "RUN-BAD", "title": "x", "description": "too short"},
        config={"configurable": {"thread_id": "RUN-BAD"}},
    )
    assert result["errors"]
    assert "requirements" not in result.get("completed_phases", [])


@pytest.mark.asyncio
async def test_async_submission_lifecycle(service: DeliveryPlanningService) -> None:
    import asyncio

    run_id = await service.submit(CHANGE)
    for _ in range(100):
        record = await service.run_store.get(run_id)
        if record.status in (RunStatus.completed, RunStatus.failed):
            break
        await asyncio.sleep(0.05)
    assert record.status == RunStatus.completed
    assert record.plan is not None and record.plan.tickets


@pytest.mark.asyncio
async def test_checkpointing_records_thread_state(service: DeliveryPlanningService) -> None:
    config = {"configurable": {"thread_id": "RUN-CKPT"}}
    await service.graph.ainvoke(
        {"run_id": "RUN-CKPT", "title": CHANGE.title, "description": CHANGE.description},
        config=config,
    )
    snapshot = await service.graph.aget_state(config)
    assert snapshot.values["tickets"], "checkpointer must persist final state"
