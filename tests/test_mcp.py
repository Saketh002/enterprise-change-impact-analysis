"""MCP layer tests: tool contracts of each server plus registry fallback."""
import pytest

from app.core.config import settings
from app.knowledge.issue_tracker import IssueTracker
from app.mcp.registry import McpRegistry
from app.schemas import DeliveryTask
from mcp_servers import docs_server, graph_server, sql_server


def test_jira_tracker_create_update_link() -> None:
    tracker = IssueTracker(project_key="TST")
    epic = tracker.create_issue("Epic", "The epic", issue_type="Epic")
    story = tracker.create_issue("Story", "The story", parent_key=epic["key"])
    link = tracker.link_issues(story["key"], epic["key"], "is child of")

    assert epic["key"].startswith("TST-")
    assert link["type"] == "is child of"
    fetched = tracker.get_issue(story["key"])
    assert fetched["links"] and fetched["parent_key"] == epic["key"]

    updated = tracker.update_issue(story["key"], {"status": "in progress"})
    assert updated["status"] == "in progress"


def test_graph_server_tool_finds_impacted_systems() -> None:
    result = graph_server.find_impacted_systems("Change payment and billing flows")
    names = {system["name"] for system in result["systems"]}
    assert "Billing Platform" in names


def test_docs_server_tool_returns_scored_results() -> None:
    result = docs_server.search_documents("identity access management", limit=2)
    assert result["results"]
    assert all({"source", "title", "snippet", "confidence"} <= set(r) for r in result["results"])


def test_sql_server_rejects_writes_and_falls_back_to_sqlite() -> None:
    blocked = sql_server.run_query("DELETE FROM service_catalog")
    assert "error" in blocked

    result = sql_server.run_query("SELECT name, team FROM service_catalog ORDER BY name")
    assert result["rows"]
    assert result["backend"] in ("postgresql", "sqlite-fallback")


def test_mcp_servers_register_expected_tools() -> None:
    import asyncio

    from mcp_servers import jira_server

    async def names(server) -> set[str]:
        return {tool.name for tool in await server.mcp.list_tools()}

    assert {"create_issue", "update_issue", "link_issues", "get_issue"} <= asyncio.run(
        names(jira_server)
    )
    assert "search_documents" in asyncio.run(names(docs_server))
    assert {"find_impacted_systems", "get_system_dependencies"} <= asyncio.run(
        names(graph_server)
    )
    assert {"run_query", "list_tables"} <= asyncio.run(names(sql_server))


@pytest.mark.asyncio
async def test_registry_local_mode_serves_all_contracts() -> None:
    registry = McpRegistry(settings=settings, mode="local")

    documents = await registry.search_documents("billing invoice")
    systems = await registry.find_impacted_systems("billing invoice change")
    ticket = await registry.create_ticket(
        DeliveryTask(title="Test task", owner_team="team", description="d", task_type="task")
    )

    assert documents and systems
    assert ticket["key"].startswith("ECIA-")
    assert registry.last_backend["jira"] == "local"
