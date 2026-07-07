"""Confluence / SharePoint MCP server.

Serves enterprise document search over MCP, backed by the RAG vector index.
Run one instance per source system (SOURCE=confluence|sharepoint) or leave
SOURCE unset to search every source.
"""
import os

from mcp.server.fastmcp import FastMCP

from app.core.config import settings
from app.knowledge.documents import DocumentIndex

SOURCE = os.getenv("SOURCE") or None

mcp = FastMCP(
    f"{SOURCE or 'docs'}-mcp",
    host="0.0.0.0",
    port=int(os.getenv("MCP_PORT", "8102")),
)
index = DocumentIndex(settings, source_filter=SOURCE)


@mcp.tool()
def search_documents(query: str, limit: int = 4) -> dict:
    """Semantic search over enterprise architecture documents."""
    return {"results": index.search(query, limit=limit)}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
