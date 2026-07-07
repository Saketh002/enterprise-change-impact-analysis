from typing import Annotated, TypedDict

from app.schemas import (
    DeliveryTask,
    Estimate,
    Evidence,
    ImpactedSystem,
    Requirement,
    Risk,
    TicketResult,
)


def append_list(left: list, right: list | None) -> list:
    return left + (right or [])


class DeliveryState(TypedDict, total=False):
    run_id: str
    title: str
    description: str
    priority: str
    next_agent: str
    # Reducer-backed lists: parallel branches (documentation ∥ impact,
    # risk ∥ estimation) merge safely via append semantics.
    completed_phases: Annotated[list[str], append_list]
    errors: Annotated[list[str], append_list]
    requirements: Annotated[list[Requirement], append_list]
    assumptions: Annotated[list[str], append_list]
    dependencies: Annotated[list[str], append_list]
    evidence: Annotated[list[Evidence], append_list]
    impacted_systems: Annotated[list[ImpactedSystem], append_list]
    tasks: Annotated[list[DeliveryTask], append_list]
    estimates: Annotated[list[Estimate], append_list]
    risks: Annotated[list[Risk], append_list]
    tickets: Annotated[list[TicketResult], append_list]
