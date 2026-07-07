"""Delivery-run persistence: PostgreSQL when reachable, in-memory otherwise."""
import json
import logging
from datetime import datetime, timezone

from app.core.config import Settings
from app.schemas import DeliveryPlan, RunRecord, RunStatus

logger = logging.getLogger(__name__)

_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS delivery_runs (
    run_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    error TEXT,
    plan JSONB
)
"""


class InMemoryRunStore:
    kind = "in-memory"

    def __init__(self) -> None:
        self._runs: dict[str, RunRecord] = {}

    async def start(self) -> None:
        return None

    async def stop(self) -> None:
        return None

    async def create(self, record: RunRecord) -> None:
        self._runs[record.run_id] = record

    async def update(
        self,
        run_id: str,
        status: RunStatus,
        plan: DeliveryPlan | None = None,
        error: str | None = None,
    ) -> None:
        record = self._runs[run_id]
        record.status = status
        record.updated_at = datetime.now(timezone.utc)
        if plan is not None:
            record.plan = plan
        if error is not None:
            record.error = error

    async def get(self, run_id: str) -> RunRecord | None:
        return self._runs.get(run_id)

    async def list(self, limit: int = 50) -> list[RunRecord]:
        runs = sorted(self._runs.values(), key=lambda record: record.created_at, reverse=True)
        return runs[:limit]


class PostgresRunStore:
    kind = "postgres"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._pool = None

    async def start(self) -> None:
        from psycopg_pool import AsyncConnectionPool

        self._pool = AsyncConnectionPool(
            self.settings.database_url, min_size=1, max_size=5, open=False, timeout=5
        )
        await self._pool.open(wait=True, timeout=5)
        async with self._pool.connection() as connection:
            await connection.execute(_TABLE_SQL)

    async def stop(self) -> None:
        if self._pool is not None:
            await self._pool.close()

    async def create(self, record: RunRecord) -> None:
        async with self._pool.connection() as connection:
            await connection.execute(
                "INSERT INTO delivery_runs (run_id, title, status, created_at, updated_at) "
                "VALUES (%s, %s, %s, %s, %s)",
                (record.run_id, record.title, record.status.value, record.created_at, record.updated_at),
            )

    async def update(
        self,
        run_id: str,
        status: RunStatus,
        plan: DeliveryPlan | None = None,
        error: str | None = None,
    ) -> None:
        async with self._pool.connection() as connection:
            await connection.execute(
                "UPDATE delivery_runs SET status = %s, updated_at = %s, "
                "plan = COALESCE(%s::jsonb, plan), error = COALESCE(%s, error) WHERE run_id = %s",
                (
                    status.value,
                    datetime.now(timezone.utc),
                    plan.model_dump_json() if plan else None,
                    error,
                    run_id,
                ),
            )

    async def get(self, run_id: str) -> RunRecord | None:
        async with self._pool.connection() as connection:
            cursor = await connection.execute(
                "SELECT run_id, title, status, created_at, updated_at, error, plan "
                "FROM delivery_runs WHERE run_id = %s",
                (run_id,),
            )
            row = await cursor.fetchone()
        return self._to_record(row) if row else None

    async def list(self, limit: int = 50) -> list[RunRecord]:
        async with self._pool.connection() as connection:
            cursor = await connection.execute(
                "SELECT run_id, title, status, created_at, updated_at, error, plan "
                "FROM delivery_runs ORDER BY created_at DESC LIMIT %s",
                (limit,),
            )
            rows = await cursor.fetchall()
        return [self._to_record(row) for row in rows]

    @staticmethod
    def _to_record(row) -> RunRecord:
        plan_raw = row[6]
        if isinstance(plan_raw, str):
            plan_raw = json.loads(plan_raw)
        return RunRecord(
            run_id=row[0],
            title=row[1],
            status=RunStatus(row[2]),
            created_at=row[3],
            updated_at=row[4],
            error=row[5],
            plan=DeliveryPlan.model_validate(plan_raw) if plan_raw else None,
        )


async def create_run_store(settings: Settings):
    store = PostgresRunStore(settings)
    try:
        await store.start()
        logger.info("Run persistence on PostgreSQL.")
        return store
    except Exception as error:  # noqa: BLE001
        logger.warning("PostgreSQL unavailable (%s); using in-memory run store.", error)
        fallback = InMemoryRunStore()
        await fallback.start()
        return fallback
