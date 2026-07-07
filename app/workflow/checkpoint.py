"""Checkpointer factory: PostgreSQL when reachable, in-memory otherwise."""
import logging
from contextlib import AsyncExitStack

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver

from app.core.config import Settings

logger = logging.getLogger(__name__)


class CheckpointerManager:
    """Owns the checkpointer lifecycle (Postgres connections need setup and
    teardown, which we bind to the FastAPI lifespan)."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.kind = "memory"
        self._stack = AsyncExitStack()

    async def start(self) -> BaseCheckpointSaver:
        try:
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

            saver_context = AsyncPostgresSaver.from_conn_string(self.settings.database_url)
            saver = await self._stack.enter_async_context(saver_context)
            await saver.setup()
            self.kind = "postgres"
            logger.info("LangGraph checkpointing on PostgreSQL.")
            return saver
        except Exception as error:  # noqa: BLE001
            logger.warning("PostgreSQL checkpointer unavailable (%s); using MemorySaver.", error)
            self.kind = "memory"
            return MemorySaver()

    async def stop(self) -> None:
        await self._stack.aclose()
