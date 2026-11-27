
from dataclasses import dataclass
from enum import Enum


class ExecutionStatus(str, Enum):

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    BLOCKED = "blocked"
    UNCERTAIN = "uncertain"


@dataclass(frozen=True)
class RoutineOperation:

    operation_id: str
    routine_code: str
    description: str

    tab: str | None = None
    option: int | None = None
    branch: int | None = None
    month: int | None = None
