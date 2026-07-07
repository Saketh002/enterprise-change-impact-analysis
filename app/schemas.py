from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class RunStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class TaskType(str, Enum):
    epic = "epic"
    feature = "feature"
    story = "story"
    task = "task"
    analysis = "analysis"


# ---------------------------------------------------------------------------
# API input
# ---------------------------------------------------------------------------
class ChangeRequest(BaseModel):
    title: str = Field(..., min_length=3)
    description: str = Field(..., min_length=20)
    priority: Priority = Priority.medium
    requester: str | None = None
    target_date: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Domain models produced by agents
# ---------------------------------------------------------------------------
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
    id: str = Field(default_factory=lambda: f"TASK-{uuid4().hex[:8].upper()}")
    title: str
    task_type: str = "task"
    parent_id: str | None = None
    owner_team: str
    description: str
    acceptance_criteria: list[str] = Field(default_factory=list)
    story_points: int | None = Field(default=None, ge=1)


class Estimate(BaseModel):
    scope: str = "overall"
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
    task_id: str | None = None
    url: str | None = None
    status: str = "created"
    linked_to: list[str] = Field(default_factory=list)


class DeliveryPlan(BaseModel):
    run_id: str
    requirements: list[Requirement] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    impacted_systems: list[ImpactedSystem] = Field(default_factory=list)
    tasks: list[DeliveryTask] = Field(default_factory=list)
    estimates: list[Estimate] = Field(default_factory=list)
    risks: list[Risk] = Field(default_factory=list)
    tickets: list[TicketResult] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Run lifecycle (persisted)
# ---------------------------------------------------------------------------
class RunRecord(BaseModel):
    run_id: str
    title: str
    status: RunStatus = RunStatus.pending
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    error: str | None = None
    plan: DeliveryPlan | None = None


class RunSubmission(BaseModel):
    run_id: str
    status: RunStatus
    detail: str = "Change request accepted for analysis."


# ---------------------------------------------------------------------------
# Structured LLM outputs (one schema per reasoning agent)
# ---------------------------------------------------------------------------
class RequirementItem(BaseModel):
    statement: str
    rationale: str | None = None


class RequirementAnalysisOutput(BaseModel):
    requirements: list[RequirementItem]
    assumptions: list[str]
    dependencies: list[str]


class PlannedItem(BaseModel):
    title: str
    task_type: TaskType
    parent_title: str | None = Field(
        default=None, description="Title of the parent epic/feature/story, if any."
    )
    owner_team: str
    description: str
    acceptance_criteria: list[str] = Field(default_factory=list)
    story_points: int | None = Field(default=None, ge=1, le=21)


class PlanningOutput(BaseModel):
    items: list[PlannedItem]


class RiskItem(BaseModel):
    category: str = Field(description="technical | security | integration | operational")
    severity: Priority
    description: str
    mitigation: str


class RiskOutput(BaseModel):
    risks: list[RiskItem]


class EstimationOutput(BaseModel):
    story_points: int = Field(ge=1)
    complexity: str
    timeline_days: int = Field(ge=1)
    rationale: str
