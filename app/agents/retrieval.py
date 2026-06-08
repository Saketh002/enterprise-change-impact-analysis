from app.agents.base import Agent
from app.mcp.registry import McpRegistry
from app.schemas import Evidence
from app.workflow.state import DeliveryState


class DocumentationRetrievalAgent(Agent):
    name = "documentation"

    def __init__(self, registry: McpRegistry) -> None:
        self.registry = registry

    async def run(self, state: DeliveryState) -> DeliveryState:
        query = " ".join([state.get("title", ""), state.get("description", "")]).strip()
        results = await self.registry.search_documents(query)
        evidence = [
            Evidence(
                source=item["source"],
                title=item["title"],
                snippet=item["snippet"],
                confidence=item.get("confidence", 0.75),
            )
            for item in results
        ]
        return {"evidence": evidence}

