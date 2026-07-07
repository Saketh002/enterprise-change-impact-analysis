import pytest

from app.agents.estimation import EstimationAgent
from app.agents.impact import ImpactAnalysisAgent
from app.agents.planning import PlanningAgent
from app.agents.requirements import RequirementAnalysisAgent
from app.agents.supervisor import SupervisorAgent
from app.core.config import settings
from app.mcp.registry import McpRegistry


@pytest.fixture
def registry() -> McpRegistry:
    return McpRegistry(settings=settings, mode="local")


@pytest.mark.asyncio
async def test_supervisor_rejects_empty_description() -> None:
    result = await SupervisorAgent().run({"description": ""})
    assert result["next_agent"] == "end"
    assert result["errors"]


@pytest.mark.asyncio
async def test_requirement_agent_extracts_requirements() -> None:
    agent = RequirementAnalysisAgent(llm=None)
    state = {
        "description": "Add invoice search to the customer portal. Update analytics reporting for invoice activity."
    }

    result = await agent.run(state)

    assert len(result["requirements"]) == 2
    assert result["assumptions"]
    assert result["dependencies"]


@pytest.mark.asyncio
async def test_impact_agent_finds_systems_via_knowledge_graph(registry: McpRegistry) -> None:
    agent = ImpactAnalysisAgent(registry)

    result = await agent.run({"description": "Payment data must flow into analytics reporting."})

    names = {system.name for system in result["impacted_systems"]}
    assert "Billing Platform" in names
    assert "Enterprise Data Warehouse" in names


@pytest.mark.asyncio
async def test_impact_agent_expands_downstream_dependencies(registry: McpRegistry) -> None:
    agent = ImpactAnalysisAgent(registry)

    result = await agent.run({"description": "Change the login and authentication flow."})

    names = {system.name for system in result["impacted_systems"]}
    assert "Identity Service" in names
    # Customer Portal depends on Identity Service -> indirectly impacted.
    assert "Customer Portal" in names


@pytest.mark.asyncio
async def test_planning_produces_epic_story_task_hierarchy(registry: McpRegistry) -> None:
    impact = await ImpactAnalysisAgent(registry).run({"description": "Billing invoice change"})
    planned = await PlanningAgent(llm=None).run(impact)

    types = {task.task_type for task in planned["tasks"]}
    assert {"epic", "story", "task"} <= types
    children = [task for task in planned["tasks"] if task.parent_id]
    assert children, "stories/tasks must link to their parent epic"


@pytest.mark.asyncio
async def test_estimation_is_bounded(registry: McpRegistry) -> None:
    impact = await ImpactAnalysisAgent(registry).run({"description": "Billing change"})
    planned = await PlanningAgent(llm=None).run(impact)
    estimated = await EstimationAgent(llm=None).run({**impact, **planned})

    estimate = estimated["estimates"][0]
    assert 3 <= estimate.story_points <= 21
    assert estimate.timeline_days >= 5
