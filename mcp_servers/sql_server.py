"""SQL MCP server.

Read-only SQL access to the operational PostgreSQL database (delivery runs,
service catalog).  Falls back to an in-memory SQLite mirror of the service
catalog when PostgreSQL is unreachable.
"""
import os
import re
import sqlite3

from mcp.server.fastmcp import FastMCP

from app.core.config import settings
from app.knowledge import catalog

mcp = FastMCP(
    "sql-mcp",
    host="0.0.0.0",
    port=int(os.getenv("MCP_PORT", "8105")),
)

_FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|truncate|grant)\b", re.I)


def _sqlite_fallback() -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute(
        "CREATE TABLE service_catalog (name TEXT, type TEXT, team TEXT, dependencies TEXT)"
    )
    connection.executemany(
        "INSERT INTO service_catalog VALUES (?, ?, ?, ?)",
        [
            (system["name"], system["type"], system["team"], ",".join(system["depends_on"]))
            for system in catalog.load_systems()
        ],
    )
    return connection


@mcp.tool()
def run_query(sql: str, limit: int = 50) -> dict:
    """Execute a read-only SQL query and return rows."""
    if _FORBIDDEN.search(sql):
        return {"error": "Only read-only queries are allowed.", "rows": []}
    try:
        import psycopg

        with psycopg.connect(settings.database_url, connect_timeout=3) as connection:
            with connection.cursor() as cursor:
                cursor.execute(sql)
                columns = [c.name for c in cursor.description or []]
                rows = [dict(zip(columns, row)) for row in cursor.fetchmany(limit)]
                return {"rows": rows, "backend": "postgresql"}
    except Exception:  # noqa: BLE001
        connection = _sqlite_fallback()
        rows = [dict(row) for row in connection.execute(sql).fetchmany(limit)]
        return {"rows": rows, "backend": "sqlite-fallback"}


@mcp.tool()
def list_tables() -> dict:
    """List queryable tables."""
    return {"tables": ["service_catalog", "delivery_runs"]}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
