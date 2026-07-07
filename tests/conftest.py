import os

# Force local (in-process) MCP backends and offline behaviour before any
# app module is imported, so tests are deterministic and network-free.
os.environ.setdefault("MCP_MODE", "local")
os.environ.setdefault("ANTHROPIC_API_KEY", "")
os.environ.setdefault("OPENAI_API_KEY", "")
os.environ.setdefault("DATABASE_URL", "postgresql://invalid:invalid@localhost:1/none")
os.environ.setdefault("VECTOR_STORE_URL", "http://localhost:1")
