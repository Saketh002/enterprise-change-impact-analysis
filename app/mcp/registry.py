"""Registry of enterprise MCP integrations.

Modes:
  * ``live``  - calls only go to the MCP servers.
  * ``local`` - calls only use the in-process knowledge backends.
  * ``auto``  - tries the MCP server first, degrades to local on failure.

The local backends implement the exact same tool contracts as the MCP
servers, so agents never need to know which path served a call.
"""
import asyncio
import logging
from typing import Any, Callable

from app.core.config import Settings
from app.knowledge import catalog
from app.knowledge.documents import get_default_index
from app.knowledge.issue_tracker import tracker
from app.mcp.client import McpToolClient
from app.schemas import DeliveryTask

logger = logging.getLogger(__name__)


class McpRegistry:
    def __init__(self, settings: Settings, mode: str | None = None) -> None:
        self.settings = settings
        self.mode = mode or settings.mcp_mode
        timeout = settings.mcp_timeout_seconds
        self.clients: dict[str, McpToolClient] = {
            "jira": McpToolClient(settings.jira_mcp_url, timeout),
            "confluence": McpToolClient(settings.confluence_mcp_url, timeout),
            "sharepoint": McpToolClient(settings.sharepoint_mcp_url, timeout),
            "neo4j": McpToolClient(settings.neo4j_mcp_url, timeout),
            "sql": McpToolClient(settings.sql_mcp_url, timeout),
        }
        self.last_backend: dict[str, str] = {}

    async def _call(
        self,
        server: str,
        tool: str,
        arguments: dict[str, Any],
        fallback: Callable[[], Any],
    ) -> Any:
        if self.mode != "local":
            try:
                result = await asyncio.wait_for(
                    self.clients[server].call_tool(tool, arguments),
                    timeout=self.settings.mcp_timeout_seconds,
                )
                self.last_backend[server] = "mcp"
                return result
            except Exception as error:  # noqa: BLE001
                if self.mode == "live":
                    raise
                logger.warning(
                    "MCP %s.%s unreachable (%s); using local backend.", server, tool, error
                )
        self.last_backend[server] = "local"
        return fallback()

    # -- Documentation (Confluence + SharePoint MCPs) -----------------------
    async def search_documents(self, query: str, limit: int = 4) -> list[dict]:
        async def _one(server: str) -> list[dict]:
            result = await self._call(
                server,
                "search_documents",
                {"query": query, "limit": limit},
                lambda: {"results": get_default_index().search(query, limit=limit)},
            )
            return result.get("results", [])

        confluence, sharepoint = await asyncio.gather(_one("confluence"), _one("sharepoint"))
        merged: dict[str, dict] = {}
        for item in confluence + sharepoint:
            merged.setdefault(f"{item['source']}::{item['title']}", item)
        return sorted(merged.values(), key=lambda item: item.get("confidence", 0), reverse=True)[
            : limit * 2
        ]

    # -- Knowledge graph (Neo4j MCP) ----------------------------------------
    async def find_impacted_systems(self, description: str) -> list[dict]:
        result = await self._call(
            "neo4j",
            "find_impacted_systems",
            {"description": description},
            lambda: {"systems": catalog.find_impacted_systems(description)},
        )
        return result.get("systems", [])

    # -- Issue tracking (JIRA MCP) --------------------------------------------
    async def create_ticket(self, task: DeliveryTask, parent_key: str | None = None) -> dict:
        return await self._call(
            "jira",
            "create_issue",
            {
                "summary": task.title,
                "description": task.description,
                "issue_type": task.task_type.capitalize(),
                "team": task.owner_team,
                "acceptance_criteria": task.acceptance_criteria,
                "parent_key": parent_key,
            },
            lambda: tracker.create_issue(
                task.title,
                task.description,
                task.task_type.capitalize(),
                task.owner_team,
                task.acceptance_criteria,
                parent_key,
            ),
        )

    async def link_tickets(self, inward_key: str, outward_key: str, link_type: str = "relates to") -> dict:
        return await self._call(
            "jira",
            "link_issues",
            {"inward_key": inward_key, "outward_key": outward_key, "link_type": link_type},
            lambda: tracker.link_issues(inward_key, outward_key, link_type),
        )

    # -- Operational data (SQL MCP) -------------------------------------------
    async def run_sql(self, sql: str, limit: int = 50) -> dict:
        return await self._call(
            "sql",
            "run_query",
            {"sql": sql, "limit": limit},
            lambda: {"rows": [], "backend": "unavailable"},
        )
