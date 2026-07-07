# Enterprise Change Impact Analysis & Delivery Planning System

A backend-only, AI-powered multi-agent platform that takes an enterprise change
request and produces a complete delivery plan: extracted requirements, impacted
systems (via a knowledge graph), supporting documentation evidence (via RAG),
a JIRA-ready backlog with epics/stories/tasks, risk assessment, estimates, and
automatically created tickets — orchestrated with **LangGraph** and integrated
through **MCP (Model Context Protocol)** servers.

## Architecture

### Agents (LangGraph nodes)

| Agent | Responsibility | Integration |
|---|---|---|
| Supervisor | Validation, routing, plan review gate | — |
| Requirement Analysis | Requirements, assumptions, dependencies | LLM (structured output) |
| Documentation Retrieval | Evidence from enterprise docs | Confluence MCP + SharePoint MCP (vector search) |
| Impact Analysis | Impacted apps / APIs / databases | Neo4j MCP (knowledge graph) |
| Planning | Epics → features → stories → tasks | LLM (structured output) |
| Risk | Technical / security / integration risks | LLM (structured output) |
| Estimation | Story points, complexity, timeline | LLM (structured output) |
| JIRA | Create + link issues preserving hierarchy | JIRA MCP |

### Workflow

```mermaid
flowchart TD
    START --> SUP[Supervisor]
    SUP -->|invalid| END1[END]
    SUP --> REQ[Requirement Analysis]
    REQ --> DOC[Documentation Retrieval]
    REQ --> IMP[Impact Analysis]
    DOC --> PLAN[Planning]
    IMP --> PLAN
    PLAN --> RISK[Risk]
    PLAN --> EST[Estimation]
    RISK --> REV[Supervisor Review]
    EST --> REV
    REV -->|no tickets needed| END2[END]
    REV --> JIRA[JIRA Agent]
    JIRA --> END3[END]
```

LangGraph features used: `StateGraph` with reducer-backed state, **conditional
edges** (supervisor routing, review gate), **parallel execution** (documentation ∥
impact, risk ∥ estimation with fan-in joins), **RetryPolicy** on MCP-dependent
nodes, and **checkpointing** (PostgreSQL `AsyncPostgresSaver`, in-memory fallback).

### MCP servers (`mcp_servers/`)

Four servers speak the MCP streamable-HTTP transport with registered tools:

| Server | Port | Tools |
|---|---|---|
| `jira_server` | 8101 | `create_issue`, `update_issue`, `link_issues`, `get_issue` |
| `docs_server` (Confluence :8102 / SharePoint :8103) | 8102/8103 | `search_documents` |
| `graph_server` (Neo4j) | 8104 | `find_impacted_systems`, `get_system_dependencies` |
| `sql_server` | 8105 | `run_query` (read-only), `list_tables` |

The agent side (`app/mcp/`) uses a real MCP protocol client with tool
discovery. `MCP_MODE=auto` tries live servers and degrades gracefully to
identical in-process backends, so the platform runs end-to-end with zero
infrastructure — or fully distributed with `docker compose`.

### Graceful degradation, by design

| Capability | Preferred backend | Fallback |
|---|---|---|
| Agent reasoning | Anthropic / OpenAI structured outputs | Deterministic heuristics |
| Document search (RAG) | Qdrant vector DB | In-memory cosine store |
| Knowledge graph | Neo4j (Cypher) | In-memory system catalog |
| Checkpointing | PostgreSQL | MemorySaver |
| Run persistence | PostgreSQL | In-memory store |
| Tickets | JIRA MCP server | In-process issue tracker |

`GET /health` reports which backend each component is actually using.

## API

| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/change-requests/analyze` | Synchronous analysis → full `DeliveryPlan` |
| POST | `/api/v1/change-requests` | Async submission → `202` + `run_id` |
| GET | `/api/v1/runs/{run_id}` | Run status + persisted plan |
| GET | `/api/v1/runs` | Recent runs |
| GET | `/api/v1/workflow/graph` | Mermaid view of the compiled graph |
| GET | `/health` | Component/backend health |

### Example

```bash
curl -X POST http://localhost:8000/api/v1/change-requests/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Introduce usage-based billing",
    "description": "Customers should be billed based on monthly usage. Update invoice generation, expose usage data in the customer portal, and feed analytics reporting for finance.",
    "priority": "high"
  }'
```

Returns requirements, evidence, impacted systems, an epic/story/task backlog,
risks, estimates, and created JIRA tickets (linked child → epic).

## Running

### Docker (full stack: API + 5 MCP servers + Postgres + Qdrant + Neo4j)

```bash
docker compose up --build
# API on :8000, Swagger UI at http://localhost:8000/docs
```

### Local (zero infrastructure)

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload   # falls back to in-process backends
```

### Enabling the LLM

Set `ANTHROPIC_API_KEY` (or `OPENAI_API_KEY`) in `.env` — agents switch from
deterministic heuristics to structured LLM outputs automatically. See
`.env.example` for all settings.

### Tests

```bash
python -m pytest   # 28 tests: agents, workflow, API, RAG, MCP contracts
```

## Project layout

```
app/
  agents/       # 8 agents (supervisor, requirements, retrieval, impact,
                #  planning, risk, estimation, jira)
  api/          # FastAPI routes
  core/         # settings
  db/           # run persistence (Postgres / in-memory)
  knowledge/    # system catalog, document corpus, issue tracker
  llm/          # structured-output LLM client (Anthropic/OpenAI)
  mcp/          # MCP protocol client + registry with fallback
  rag/          # embeddings + vector store (Qdrant / in-memory)
  workflow/     # LangGraph state, graph, checkpointing
mcp_servers/    # JIRA, Confluence/SharePoint, Neo4j, SQL MCP servers
data/           # seed knowledge graph + document corpus
tests/          # pytest suite
```
