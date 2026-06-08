# Enterprise Change Impact Analysis

Backend-only, production-style multi-agent platform for enterprise change request analysis. It uses FastAPI for APIs, LangGraph for orchestration, structured Pydantic outputs, MCP client boundaries for enterprise systems, and Docker Compose for local infrastructure.

## What It Does

- Extracts requirements, assumptions, and dependencies from a change request.
- Retrieves supporting architecture evidence through Confluence and SharePoint MCP adapters.
- Identifies impacted applications, APIs, databases, and dependencies through a Neo4j MCP adapter.
- Generates epics, stories, delivery tasks, estimates, risks, and JIRA ticket payloads.
- Runs with deterministic offline MCP fallbacks for local demos, then can be pointed at real MCP servers through environment variables.

## Architecture

```mermaid
flowchart LR
    A[FastAPI] --> B[Supervisor Agent]
    B --> C[Requirement Agent]
    C --> D[Documentation Agent]
    D --> E[Impact Analysis Agent]
    E --> F[Planning Agent]
    F --> G[Risk Agent]
    G --> H[Estimation Agent]
    H --> I[JIRA Agent]
    D -. MCP .-> J[Confluence / SharePoint]
    E -. MCP .-> K[Neo4j Knowledge Graph]
    I -. MCP .-> L[JIRA]
```

## Run Locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://localhost:8000/docs`.

## Analyze A Change Request

```bash
curl -X POST http://localhost:8000/api/v1/change-requests/analyze ^
  -H "Content-Type: application/json" ^
  -d "{\"title\":\"Invoice search\",\"description\":\"Add invoice search to the customer portal. Update analytics reporting for invoice activity.\",\"priority\":\"high\"}"
```

## Docker

```bash
docker compose up --build
```

The API starts on `http://localhost:8000` with PostgreSQL, Qdrant, and Neo4j available for production integration work.

## Project Layout

- `app/api`: FastAPI routes.
- `app/agents`: Supervisor, requirement, retrieval, impact, planning, risk, estimation, and JIRA agents.
- `app/workflow`: LangGraph state and graph assembly.
- `app/mcp`: MCP HTTP client and registry for JIRA, Neo4j, Confluence, SharePoint, and SQL MCP servers.
- `app/services`: Application service layer.
- `tests`: Focused async tests for agent behavior.

## Validation

```bash
pytest
```

