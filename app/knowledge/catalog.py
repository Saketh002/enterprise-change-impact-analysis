"""Enterprise system catalog / dependency graph.

Backs the Neo4j MCP server.  When a live Neo4j instance is configured the
server mirrors this seed data into the graph and queries it with Cypher;
otherwise queries run against the in-memory catalog so the platform works
without infrastructure.
"""
import json
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "seed_graph.json"


@lru_cache
def load_systems() -> list[dict]:
    return json.loads(DATA_PATH.read_text())["systems"]


def find_impacted_systems(description: str) -> list[dict]:
    """Keyword-match the change description against system tags and expand
    one level of downstream dependencies."""
    tokens = {token.strip(".,;:()'\"").lower() for token in description.split()}
    systems = load_systems()
    by_name = {system["name"]: system for system in systems}

    direct: dict[str, dict] = {}
    for system in systems:
        matched = tokens.intersection(system["tags"])
        if matched:
            direct[system["name"]] = _to_impact(system, sorted(matched))

    # Expand: systems that depend on a directly impacted system are impacted too.
    for system in systems:
        if system["name"] in direct:
            continue
        upstream = [dep for dep in system["depends_on"] if dep in direct]
        if upstream:
            direct[system["name"]] = {
                "name": system["name"],
                "type": system["type"],
                "team": system["team"],
                "impact": f"Indirectly impacted through dependency on {', '.join(upstream)}.",
                "dependencies": system["depends_on"],
                "apis": system.get("apis", []),
                "databases": system.get("databases", []),
            }

    return list(direct.values())


def get_system_dependencies(name: str) -> dict:
    for system in load_systems():
        if system["name"].lower() == name.lower():
            return {
                "name": system["name"],
                "depends_on": system["depends_on"],
                "apis": system.get("apis", []),
                "databases": system.get("databases", []),
                "team": system["team"],
            }
    return {"name": name, "depends_on": [], "apis": [], "databases": [], "team": "unknown"}


def _to_impact(system: dict, matched: list[str]) -> dict:
    return {
        "name": system["name"],
        "type": system["type"],
        "team": system["team"],
        "impact": f"Directly impacted (matched: {', '.join(matched)}). "
        f"Owned by {system['team']}.",
        "dependencies": system["depends_on"],
        "apis": system.get("apis", []),
        "databases": system.get("databases", []),
    }
