from fastapi import APIRouter, HTTPException, Request

from app.schemas import ChangeRequest, DeliveryPlan, RunRecord, RunStatus, RunSubmission
from app.services.delivery import DeliveryPlanningService

router = APIRouter(prefix="/api/v1", tags=["delivery-planning"])


def _service(request: Request) -> DeliveryPlanningService:
    return request.app.state.service


@router.post("/change-requests/analyze", response_model=DeliveryPlan)
async def analyze_change_request(request: Request, change: ChangeRequest) -> DeliveryPlan:
    """Run the full multi-agent workflow synchronously and return the plan."""
    return await _service(request).analyze(change)


@router.post("/change-requests", response_model=RunSubmission, status_code=202)
async def submit_change_request(request: Request, change: ChangeRequest) -> RunSubmission:
    """Accept a change request and analyze it in the background."""
    run_id = await _service(request).submit(change)
    return RunSubmission(run_id=run_id, status=RunStatus.pending)


@router.get("/runs", response_model=list[RunRecord])
async def list_runs(request: Request, limit: int = 50) -> list[RunRecord]:
    return await _service(request).run_store.list(limit=limit)


@router.get("/runs/{run_id}", response_model=RunRecord)
async def get_run(request: Request, run_id: str) -> RunRecord:
    record = await _service(request).run_store.get(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
    return record


@router.get("/workflow/graph")
async def get_workflow_graph(request: Request) -> dict:
    """Mermaid representation of the compiled LangGraph workflow."""
    graph = _service(request).graph.get_graph()
    return {"mermaid": graph.draw_mermaid()}
