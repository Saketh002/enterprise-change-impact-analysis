from fastapi import FastAPI

from app.api.routes import router
from app.core.config import settings

app = FastAPI(
    title=settings.service_name,
    version=settings.version,
    description="Multi-agent change impact analysis and delivery planning API.",
)
app.include_router(router)


@app.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": settings.service_name, "version": settings.version}

