from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    service_name: str = "Enterprise Change Impact Analysis"
    version: str = "1.0.0"

    # --- Persistence -------------------------------------------------------
    database_url: str = "postgresql://postgres:postgres@postgres:5432/change_impact"
    checkpoint_namespace: str = "delivery-plans"

    # --- Vector store (RAG) ------------------------------------------------
    vector_store_url: str = "http://qdrant:6333"
    vector_collection: str = "enterprise-docs"
    embedding_dimensions: int = 384

    # --- Knowledge graph ---------------------------------------------------
    neo4j_uri: str = "bolt://neo4j:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password"

    # --- MCP servers ---------------------------------------------------------
    # mcp_mode: "live" = only call MCP servers, "local" = only in-process
    # fallbacks, "auto" = try live and degrade gracefully to local.
    mcp_mode: str = "auto"
    jira_mcp_url: str = "http://jira-mcp:8101/mcp"
    confluence_mcp_url: str = "http://confluence-mcp:8102/mcp"
    sharepoint_mcp_url: str = "http://sharepoint-mcp:8103/mcp"
    neo4j_mcp_url: str = "http://neo4j-mcp:8104/mcp"
    sql_mcp_url: str = "http://sql-mcp:8105/mcp"
    mcp_timeout_seconds: float = 15.0

    # --- LLM -----------------------------------------------------------------
    # Provider is auto-detected from whichever API key is present.  When no
    # key is configured every agent degrades to its deterministic fallback,
    # so the platform stays fully runnable offline.
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5"
    openai_model: str = "gpt-4o"
    llm_timeout_seconds: float = 60.0
    llm_max_tokens: int = 4096

    # --- Workflow ------------------------------------------------------------
    auto_create_tickets: bool = True
    node_retry_attempts: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
