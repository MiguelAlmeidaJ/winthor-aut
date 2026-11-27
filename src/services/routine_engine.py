
from loguru import logger

from src.routines.base import ExecutionStatus
from src.routines.executor import RoutineExecutor
from src.database.execution_repository import (
    ExecutionRepository,
)


class RoutineEngine:

    def __init__(
        self,
        repository: ExecutionRepository,
        executor: RoutineExecutor,
    ):
        self.repository = repository
        self.executor = executor

    def execute_batch(self, batch_id: int):

        batch = self.repository.get_batch(batch_id)

        if batch is None:
            raise RuntimeError("Lote não encontrado")

        if not self.repository.claim_batch(batch_id):

            logger.warning(
                f"Lote {batch_id} indisponível "
                "para execução"
            )

            return False

        logger.info(
            f"Iniciando lote: {batch_id}"
        )

        try:

            routines = self.repository.get_routines(
                batch_id
            )

            if not routines:
                raise RuntimeError("Lote sem rotinas")

            for routine in routines:

                result = self.execute_routine(routine)

                if result.status != ExecutionStatus.SUCCESS:

                    self.repository.abort_batch(
                        batch_id=batch_id,
                        status=result.status.value,
                        error_message=result.message,
                    )

                    logger.warning(
                        f"Lote interrompido: "
                        f"{result.status.value}"
                    )

                    return False

            self.repository.finish_batch(
                batch_id,
                ExecutionStatus.SUCCESS.value,
            )

            logger.success(
                f"Lote {batch_id} concluído"
            )

            return True

        except BaseException:

            # Não sabemos se uma operação chegou
            # a ser efetivamente processada.
            logger.error(
                f"Interrupção inesperada no lote {batch_id}"
            )

            self.repository.abort_batch(
                batch_id=batch_id,
                status=ExecutionStatus.UNCERTAIN.value,
                error_message="Interrupção inesperada",
            )

            raise

    def execute_routine(self, routine):

        routine_id = routine["id"]
        routine_code = routine["routine_code"]

        self.repository.start_routine(routine_id)

        logger.info(
            f"Iniciando rotina {routine_code}"
        )

        operations = self.repository.get_operations(
            routine_id
        )

        if not operations:
            raise RuntimeError("Rotina sem operações")

        for operation in operations:

            operation_id = operation["id"]

            self.repository.start_operation(
                operation_id
            )

            result = self.executor.execute(operation)

            if result.status not in (
                ExecutionStatus.SUCCESS,
                ExecutionStatus.FAILED,
                ExecutionStatus.UNCERTAIN,
            ):
                raise RuntimeError(
                    "Resultado do executor inválido"
                )

            if result.status != ExecutionStatus.SUCCESS:

                # O abort_batch registra a operação ativa,
                # a rotina e o lote na mesma transação.
                return result

            self.repository.finish_operation(
                operation_id,
                ExecutionStatus.SUCCESS.value,
            )

        self.repository.finish_routine(
            routine_id,
            ExecutionStatus.SUCCESS.value,
        )

        logger.success(
            f"Rotina {routine_code} concluída"
        )

        return result
