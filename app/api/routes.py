from fastapi import APIRouter

from app.schemas import ChangeRequest, DeliveryPlan
from app.services.delivery import DeliveryPlanningService

router = APIRouter(prefix="/api/v1", tags=["delivery-planning"])
service = DeliveryPlanningService()


@router.post("/change-requests/analyze", response_model=DeliveryPlan)
async def analyze_change_request(request: ChangeRequest) -> DeliveryPlan:
    return await service.analyze(request)

