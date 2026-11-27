
from dataclasses import dataclass
from typing import Protocol

from loguru import logger

from src.routines.base import ExecutionStatus


@dataclass(frozen=True)
class ExecutionResult:

    status: ExecutionStatus

    message: str = ""


class RoutineExecutor(Protocol):

    def execute(self, operation: dict) -> ExecutionResult:
        ...


class SimulatedExecutor:

    def __init__(
        self,
        fail_at=None,
        uncertain_at=None,
    ):
        self.fail_at = fail_at
        self.uncertain_at = uncertain_at

        self.executed_operations = []

    def execute(self, operation: dict) -> ExecutionResult:

        code = operation["operation_code"]

        self.executed_operations.append(code)

        logger.info(
            f"[SIMULATION] Executando: {code}"
        )

        if code == self.fail_at:

            logger.error(
                f"[SIMULATION] Falha em {code}"
            )

            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                message="Falha simulada",
            )

        if code == self.uncertain_at:

            logger.warning(
                f"[SIMULATION] Resultado incerto: {code}"
            )

            return ExecutionResult(
                status=ExecutionStatus.UNCERTAIN,
                message="Perda de conexão simulada",
            )

        logger.success(
            f"[SIMULATION] Operação concluída: {code}"
        )

        return ExecutionResult(
            status=ExecutionStatus.SUCCESS,
            message="Processamento simulado",
        )
