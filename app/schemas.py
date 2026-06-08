from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class Priority(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class ChangeRequest(BaseModel):
    title: str = Field(..., min_length=3)
    description: str = Field(..., min_length=20)
    priority: Priority = Priority.medium
    requester: str | None = None
    target_date: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class Requirement(BaseModel):
    id: str = Field(default_factory=lambda: f"REQ-{uuid4().hex[:8].upper()}")
    statement: str
    rationale: str | None = None


class Evidence(BaseModel):
    source: str
    title: str
    snippet: str
    confidence: float = Field(ge=0, le=1)


class ImpactedSystem(BaseModel):
    name: str
    system_type: str
    impact: str
    dependencies: list[str] = Field(default_factory=list)


class DeliveryTask(BaseModel):
    title: str
    task_type: str
    owner_team: str
    description: str
    acceptance_criteria: list[str] = Field(default_factory=list)


class Estimate(BaseModel):
    story_points: int = Field(ge=1)
    complexity: str
    timeline_days: int = Field(ge=1)
    rationale: str


class Risk(BaseModel):
    category: str
    severity: Priority
    description: str
    mitigation: str


class TicketResult(BaseModel):
    external_id: str
    url: str | None = None
    status: str = "created"


class DeliveryPlan(BaseModel):
    run_id: str
    requirements: list[Requirement]
    assumptions: list[str]
    dependencies: list[str]
    evidence: list[Evidence]
    impacted_systems: list[ImpactedSystem]
    tasks: list[DeliveryTask]
    estimates: list[Estimate]
    risks: list[Risk]
    tickets: list[TicketResult]

