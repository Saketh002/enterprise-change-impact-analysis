from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    service_name: str = "Enterprise Change Impact Analysis"
    version: str = "0.1.0"
    database_url: str = "postgresql+psycopg://postgres:postgres@postgres:5432/change_impact"
    vector_store_url: str = "http://qdrant:6333"
    neo4j_uri: str = "bolt://neo4j:7687"
    jira_mcp_url: str = "http://jira-mcp:8080"
    confluence_mcp_url: str = "http://confluence-mcp:8080"
    sharepoint_mcp_url: str = "http://sharepoint-mcp:8080"
    neo4j_mcp_url: str = "http://neo4j-mcp:8080"
    sql_mcp_url: str = "http://sql-mcp:8080"
    checkpoint_namespace: str = "delivery-plans"


settings = Settings()

