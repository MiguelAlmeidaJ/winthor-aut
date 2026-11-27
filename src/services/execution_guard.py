
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from src.services.scheduler import Scheduler


@dataclass(frozen=True)
class ExecutionAuthorization:

    allowed: bool
    reason: str
    routines: tuple[str, ...]
    scheduled_at: datetime


class ExecutionGuard:

    TIMEZONE = ZoneInfo(
        Scheduler.TIMEZONE
    )

    def __init__(self, tolerance_minutes=5):

        if not 1 <= tolerance_minutes <= 15:
            raise ValueError(
                "Tolerância deve estar entre "
                "1 e 15 minutos"
            )

        self.tolerance = timedelta(
            minutes=tolerance_minutes
        )

    def evaluate(
        self,
        now: datetime | None = None,
    ) -> ExecutionAuthorization:

        if now is None:

            now = datetime.now(
                self.TIMEZONE
            )

        elif (
            now.tzinfo is None
            or now.utcoffset() is None
        ):

            raise ValueError(
                "Data precisa conter fuso horário"
            )

        now = now.astimezone(
            self.TIMEZONE
        )

        execution_date = now.date()

        scheduled_at = datetime.combine(
            execution_date,
            Scheduler.EXECUTION_TIME,
            tzinfo=self.TIMEZONE,
        )

        routines = tuple(
            Scheduler.get_routines(
                execution_date
            )
        )

        if not routines:

            return ExecutionAuthorization(
                allowed=False,
                reason="Nenhuma rotina programada",
                routines=routines,
                scheduled_at=scheduled_at,
            )

        if now < scheduled_at:

            return ExecutionAuthorization(
                allowed=False,
                reason="Horário ainda não autorizado",
                routines=routines,
                scheduled_at=scheduled_at,
            )

        deadline = (
            scheduled_at + self.tolerance
        )

        if now >= deadline:

            return ExecutionAuthorization(
                allowed=False,
                reason="Janela de execução expirada",
                routines=routines,
                scheduled_at=scheduled_at,
            )

        return ExecutionAuthorization(
            allowed=True,
            reason="Execução autorizada pelo calendário",
            routines=routines,
            scheduled_at=scheduled_at,
        )
