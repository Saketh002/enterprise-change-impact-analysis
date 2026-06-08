import pytest

from app.agents.estimation import EstimationAgent
from app.agents.impact import ImpactAnalysisAgent
from app.agents.planning import PlanningAgent
from app.agents.requirements import RequirementAnalysisAgent
from app.mcp.registry import McpRegistry
from app.core.config import settings


@pytest.mark.asyncio
async def test_requirement_agent_extracts_requirements() -> None:
    agent = RequirementAnalysisAgent()
    state = {
        "description": "Add invoice search to the customer portal. Update analytics reporting for invoice activity."
    }

    result = await agent.run(state)

    assert len(result["requirements"]) == 2
    assert result["assumptions"]
    assert result["dependencies"]


@pytest.mark.asyncio
async def test_impact_agent_uses_offline_registry_keywords() -> None:
    registry = McpRegistry(settings=settings, offline_mode=True)
    agent = ImpactAnalysisAgent(registry)

    result = await agent.run({"description": "Payment data must flow into analytics reporting."})

    names = {system.name for system in result["impacted_systems"]}
    assert "Customer Portal" in names
    assert "Billing Platform" in names
    assert "Enterprise Data Warehouse" in names


@pytest.mark.asyncio
async def test_planning_and_estimation_create_delivery_backlog() -> None:
    registry = McpRegistry(settings=settings, offline_mode=True)
    impact = await ImpactAnalysisAgent(registry).run({"description": "Billing change"})
    planned = await PlanningAgent().run(impact)
    estimated = await EstimationAgent().run({**impact, **planned})

    assert len(planned["tasks"]) >= 2
    assert estimated["estimates"][0].story_points >= 3

