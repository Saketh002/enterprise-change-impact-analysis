from app.agents.base import Agent
from app.mcp.registry import McpRegistry
from app.schemas import ImpactedSystem
from app.workflow.state import DeliveryState


class ImpactAnalysisAgent(Agent):
    name = "impact"

    def __init__(self, registry: McpRegistry) -> None:
        self.registry = registry

    async def run(self, state: DeliveryState) -> DeliveryState:
        graph_hits = await self.registry.query_knowledge_graph(state.get("description", ""))
        systems = [
            ImpactedSystem(
                name=item["name"],
                system_type=item["type"],
                impact=item["impact"],
                dependencies=item.get("dependencies", []),
            )
            for item in graph_hits
        ]
        return {"impacted_systems": systems}

