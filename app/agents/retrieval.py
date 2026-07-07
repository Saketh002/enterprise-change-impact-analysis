from app.agents.base import Agent
from app.mcp.registry import McpRegistry
from app.schemas import Evidence
from app.workflow.state import DeliveryState


class DocumentationRetrievalAgent(Agent):
    """RAG over enterprise documentation via the Confluence and SharePoint
    MCP servers (vector search underneath)."""

    name = "documentation"

    def __init__(self, registry: McpRegistry) -> None:
        self.registry = registry

    async def run(self, state: DeliveryState) -> DeliveryState:
        query_parts = [state.get("title", ""), state.get("description", "")]
        query_parts += [requirement.statement for requirement in state.get("requirements", [])[:3]]
        query = " ".join(part for part in query_parts if part).strip()

        results = await self.registry.search_documents(query)
        evidence = [
            Evidence(
                source=item.get("source", "unknown"),
                title=item.get("title", "Untitled"),
                snippet=item.get("snippet", ""),
                confidence=min(1.0, max(0.0, item.get("confidence", 0.75))),
            )
            for item in results
        ]
        return {"evidence": evidence, "completed_phases": ["documentation"]}
