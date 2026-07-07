"""Neo4j (knowledge graph) MCP server.

Answers impact-analysis queries.  If a Neo4j instance is reachable the seed
catalog is mirrored into the graph and queried with Cypher; otherwise the
in-memory catalog answers directly, keeping the tool contract identical.
"""
import logging
import os

from mcp.server.fastmcp import FastMCP

from app.core.config import settings
from app.knowledge import catalog

logger = logging.getLogger(__name__)

mcp = FastMCP(
    "neo4j-mcp",
    host="0.0.0.0",
    port=int(os.getenv("MCP_PORT", "8104")),
)

_driver = None


def _get_driver():
    global _driver
    if _driver is not None:
        return _driver
    try:
        from neo4j import GraphDatabase

        driver = GraphDatabase.driver(
            settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
        )
        driver.verify_connectivity()
        _seed_graph(driver)
        _driver = driver
        logger.info("Neo4j connected at %s", settings.neo4j_uri)
    except Exception as error:  # noqa: BLE001
        logger.warning("Neo4j unavailable (%s); using in-memory catalog.", error)
        _driver = False
    return _driver


def _seed_graph(driver) -> None:
    systems = catalog.load_systems()
    with driver.session() as session:
        session.run("MERGE (n:Meta {id: 'seed'}) SET n.loaded = true")
        for system in systems:
            session.run(
                "MERGE (s:System {name: $name}) "
                "SET s.type = $type, s.team = $team, s.tags = $tags",
                name=system["name"], type=system["type"],
                team=system["team"], tags=system["tags"],
            )
        for system in systems:
            for dep in system["depends_on"]:
                session.run(
                    "MERGE (a:System {name: $a}) MERGE (b:System {name: $b}) "
                    "MERGE (a)-[:DEPENDS_ON]->(b)",
                    a=system["name"], b=dep,
                )


@mcp.tool()
def find_impacted_systems(description: str) -> dict:
    """Find applications, APIs and databases impacted by a change description."""
    driver = _get_driver()
    if driver:
        tokens = [t.strip(".,;:()'\"").lower() for t in description.split() if len(t) > 2]
        with driver.session() as session:
            records = session.run(
                "MATCH (s:System) WHERE any(tag IN s.tags WHERE tag IN $tokens) "
                "OPTIONAL MATCH (up:System)-[:DEPENDS_ON]->(s) "
                "OPTIONAL MATCH (s)-[:DEPENDS_ON]->(down:System) "
                "RETURN s.name AS name, s.type AS type, s.team AS team, "
                "collect(DISTINCT down.name) AS dependencies, "
                "collect(DISTINCT up.name) AS dependents",
                tokens=tokens,
            )
            systems = [
                {
                    "name": record["name"],
                    "type": record["type"],
                    "team": record["team"],
                    "impact": f"Matched change keywords in the knowledge graph; "
                    f"dependents: {', '.join(filter(None, record['dependents'])) or 'none'}.",
                    "dependencies": [d for d in record["dependencies"] if d],
                }
                for record in records
            ]
            if systems:
                return {"systems": systems}
    return {"systems": catalog.find_impacted_systems(description)}


@mcp.tool()
def get_system_dependencies(name: str) -> dict:
    """Return the dependency profile of one system."""
    return catalog.get_system_dependencies(name)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
