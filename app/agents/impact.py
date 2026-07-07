from app.agents.base import Agent
from app.mcp.registry import McpRegistry
from app.schemas import ImpactedSystem
from app.workflow.state import DeliveryState


class ImpactAnalysisAgent(Agent):
    """Knowledge-graph impact analysis via the Neo4j MCP server."""

    name = "impact"

    def __init__(self, registry: McpRegistry) -> None:
        self.registry = registry

    async def run(self, state: DeliveryState) -> DeliveryState:
        description = " ".join(
            [state.get("title", ""), state.get("description", "")]
        ).strip()
        graph_hits = await self.registry.find_impacted_systems(description)
        systems = [
            ImpactedSystem(
                name=item["name"],
                system_type=item.get("type", "application"),
                impact=item.get("impact", "Impact identified by the knowledge graph."),
                dependencies=item.get("dependencies", []),
            )
            for item in graph_hits
        ]
        return {"impacted_systems": systems, "completed_phases": ["impact"]}
