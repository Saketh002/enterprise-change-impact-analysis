from app.core.config import Settings
from app.mcp.client import McpHttpClient
from app.schemas import DeliveryTask


class McpRegistry:
    def __init__(self, settings: Settings, offline_mode: bool = True) -> None:
        self.offline_mode = offline_mode
        self.jira = McpHttpClient(settings.jira_mcp_url)
        self.confluence = McpHttpClient(settings.confluence_mcp_url)
        self.sharepoint = McpHttpClient(settings.sharepoint_mcp_url)
        self.neo4j = McpHttpClient(settings.neo4j_mcp_url)
        self.sql = McpHttpClient(settings.sql_mcp_url)

    async def search_documents(self, query: str) -> list[dict]:
        if self.offline_mode:
            return [
                {
                    "source": "confluence",
                    "title": "Customer Platform Architecture",
                    "snippet": f"Architecture evidence matched for '{query[:80]}'.",
                    "confidence": 0.82,
                },
                {
                    "source": "sharepoint",
                    "title": "Enterprise API Integration Standards",
                    "snippet": "API changes require contract validation, consumer notification, and release notes.",
                    "confidence": 0.78,
                },
            ]

        confluence = await self.confluence.call_tool("search_documents", {"query": query})
        sharepoint = await self.sharepoint.call_tool("search_documents", {"query": query})
        return confluence.get("results", []) + sharepoint.get("results", [])

    async def query_knowledge_graph(self, description: str) -> list[dict]:
        if self.offline_mode:
            lower = description.lower()
            systems = [
                {
                    "name": "Customer Portal",
                    "type": "application",
                    "impact": "User-facing workflow and API contract changes.",
                    "dependencies": ["Identity Service", "Customer API"],
                }
            ]
            if any(token in lower for token in ["payment", "billing", "invoice"]):
                systems.append(
                    {
                        "name": "Billing Platform",
                        "type": "application",
                        "impact": "Billing workflow, ledger events, and reconciliation checks.",
                        "dependencies": ["Payment Gateway", "Ledger DB"],
                    }
                )
            if any(token in lower for token in ["data", "report", "analytics", "database"]):
                systems.append(
                    {
                        "name": "Enterprise Data Warehouse",
                        "type": "database",
                        "impact": "Downstream reporting schema and data lineage updates.",
                        "dependencies": ["ETL Orchestrator", "Analytics API"],
                    }
                )
            return systems

        result = await self.neo4j.call_tool("find_impacted_systems", {"description": description})
        return result.get("systems", [])

    async def create_ticket(self, task: DeliveryTask) -> dict:
        if self.offline_mode:
            slug = task.title.upper().replace(" ", "-")[:24]
            return {"external_id": f"DEMO-{abs(hash(task.title)) % 10000}", "url": None, "status": f"prepared:{slug}"}

        result = await self.jira.call_tool(
            "create_issue",
            {
                "summary": task.title,
                "description": task.description,
                "issue_type": task.task_type,
                "team": task.owner_team,
                "acceptance_criteria": task.acceptance_criteria,
            },
        )
        return {
            "external_id": result["key"],
            "url": result.get("url"),
            "status": result.get("status", "created"),
        }

