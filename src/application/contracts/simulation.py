"""Application contracts. Report payloads retain the versioned JSON fields."""
from dataclasses import dataclass
from enum import Enum
from typing import NotRequired, TypedDict


class SimulationInput(TypedDict):
    rows: list[dict]
    context: dict
    task: dict | None


class PreflightResult(TypedDict):
    blocked: bool
    scope: str
    findings: list
    snapshot_id: NotRequired[str]


@dataclass(frozen=True)
class SimulationRequest:
    inputs: SimulationInput
    check: PreflightResult
    online: bool
    use_knowledge: bool = False


class TaskState(str, Enum):
    CREATED = "CREATED"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


@dataclass(frozen=True)
class TaskError:
    kind: str
    message: str


@dataclass(frozen=True)
class SimulationResult:
    report: dict
    complete: bool


@dataclass(frozen=True)
class ReportExport:
    path: str
    report: dict
