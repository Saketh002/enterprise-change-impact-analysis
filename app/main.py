import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.core.config import settings
from app.db.runs import create_run_store
from app.services.delivery import DeliveryPlanningService
from app.workflow.checkpoint import CheckpointerManager

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    checkpoint_manager = CheckpointerManager(settings)
    checkpointer = await checkpoint_manager.start()
    run_store = await create_run_store(settings)
    app.state.checkpoint_manager = checkpoint_manager
    app.state.run_store = run_store
    app.state.service = DeliveryPlanningService(settings, checkpointer, run_store)
    yield
    await run_store.stop()
    await checkpoint_manager.stop()


app = FastAPI(
    title=settings.service_name,
    version=settings.version,
    description="Multi-agent change impact analysis and delivery planning API "
    "(LangGraph + MCP + RAG + knowledge graph).",
    lifespan=lifespan,
)
app.include_router(router)


@app.get("/health", tags=["system"])
async def health_check() -> dict:
    service: DeliveryPlanningService = app.state.service
    return {
        "status": "ok",
        "service": settings.service_name,
        "version": settings.version,
        "components": {
            "llm_provider": service.llm.provider or "deterministic-fallback",
            "mcp_mode": service.registry.mode,
            "checkpointer": app.state.checkpoint_manager.kind,
            "run_store": app.state.run_store.kind,
        },
    }
