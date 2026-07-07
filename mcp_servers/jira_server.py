"""JIRA MCP server.

Exposes issue management tools over the MCP streamable-HTTP transport.
Backed by the in-process issue tracker; point it at Atlassian's REST API in
production by replacing the tracker implementation.
"""
import os

from mcp.server.fastmcp import FastMCP

from app.knowledge.issue_tracker import tracker

mcp = FastMCP(
    "jira-mcp",
    host="0.0.0.0",
    port=int(os.getenv("MCP_PORT", "8101")),
)


@mcp.tool()
def create_issue(
    summary: str,
    description: str,
    issue_type: str = "Task",
    team: str | None = None,
    acceptance_criteria: list[str] | None = None,
    parent_key: str | None = None,
) -> dict:
    """Create a JIRA issue and return its key, url and status."""
    return tracker.create_issue(summary, description, issue_type, team, acceptance_criteria, parent_key)


@mcp.tool()
def update_issue(key: str, fields: dict) -> dict:
    """Update fields on an existing JIRA issue."""
    return tracker.update_issue(key, fields)


@mcp.tool()
def link_issues(inward_key: str, outward_key: str, link_type: str = "relates to") -> dict:
    """Link two JIRA issues (e.g. story -> epic)."""
    return tracker.link_issues(inward_key, outward_key, link_type)


@mcp.tool()
def get_issue(key: str) -> dict:
    """Fetch a JIRA issue with its links."""
    return tracker.get_issue(key)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
