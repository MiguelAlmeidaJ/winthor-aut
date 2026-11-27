
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from loguru import logger

from src.database.migrations import migrate
from src.database.execution_repository import (
    ExecutionRepository,
)
from src.services.recovery import RecoveryService


def main():

    with TemporaryDirectory() as directory:

        db_path = (
            Path(directory) / "test_recovery.db"
        )

        migrate(db_path)

        repository = ExecutionRepository(
            db_path=db_path
        )

        recovery = RecoveryService(repository)

        # Cenário 1: banco sem interrupções.

        assert recovery.inspect() == []

        assert recovery.has_unresolved_batches() is False

        logger.success(
            "Cenário 1: nenhuma interrupção"
        )

        # Cenário 2: simular interrupção na rotina 507.

        batch_id = repository.create_batch(
            date(2027, 2, 1)
        )

        assert repository.claim_batch(batch_id)

        routines = repository.get_routines(batch_id)

        routine_552 = routines[0]
        routine_507 = routines[1]
        routine_506 = routines[2]

        # Simula conclusão da rotina 552.

        repository.start_routine(
            routine_552["id"]
        )

        operation_552 = repository.get_operations(
            routine_552["id"]
        )[0]

        repository.start_operation(
            operation_552["id"]
        )

        repository.finish_operation(
            operation_552["id"],
            "success",
        )

        repository.finish_routine(
            routine_552["id"],
            "success",
        )

        # Simula início da rotina 507.

        repository.start_routine(
            routine_507["id"]
        )

        operations = repository.get_operations(
            routine_507["id"]
        )

        # Conclui as sete primeiras operações.

        for operation in operations[:7]:

            repository.start_operation(
                operation["id"]
            )

            repository.finish_operation(
                operation["id"],
                "success",
            )

        # Inicia a oitava, mas não registra conclusão.

        interrupted = operations[7]

        repository.start_operation(
            interrupted["id"]
        )

        logger.warning(
            "Simulando interrupção inesperada "
            f"em {interrupted['operation_code']}"
        )

        # Cria novas instâncias, simulando reinicialização.

        repository = ExecutionRepository(
            db_path=db_path
        )

        recovery = RecoveryService(repository)

        assert recovery.has_unresolved_batches()

        # Não pode recuperar sem acesso exclusivo.

        try:
            recovery.recover_interrupted_batches()

        except RuntimeError:
            logger.success(
                "Recuperação sem exclusividade recusada"
            )

        else:
            raise AssertionError(
                "Recuperação indevidamente autorizada"
            )

        # Ambiente temporário e isolado do teste.

        recovered = (
            recovery.recover_interrupted_batches(
                exclusive_access=True
            )
        )

        assert recovered == [batch_id]

        batch = repository.get_batch(batch_id)

        assert batch["status"] == "uncertain"

        current_routines = {
            routine["routine_code"]: routine["status"]
            for routine in repository.get_routines(
                batch_id
            )
        }

        assert current_routines == {
            "552": "success",
            "507": "uncertain",
            "506": "blocked",
        }

        current_operations = (
            repository.get_operations(
                routine_507["id"]
            )
        )

        expected = (
            ["success"] * 7
            + ["uncertain"]
            + ["blocked"] * 4
        )

        assert [
            operation["status"]
            for operation in current_operations
        ] == expected

        for operation in current_operations:

            logger.info(
                f"{operation['operation_code']} | "
                f"{operation['status']}"
            )

        logger.success(
            "Cenário 2: recuperação validada"
        )

        # Cenário 3: recuperação repetida.

        assert recovery.recover_interrupted_batches(
            exclusive_access=True
        ) == []

        assert recovery.has_unresolved_batches()

        logger.success(
            "Cenário 3: recuperação idempotente"
        )

        # Cenário 4: bloquear novos lotes.

        next_batch = repository.create_batch(
            date(2027, 2, 8)
        )

        assert repository.claim_batch(
            next_batch
        ) is False

        logger.success(
            "Cenário 4: novas execuções bloqueadas"
        )

        logger.success(
            "Todos os testes de recuperação "
            "foram concluídos"
        )


if __name__ == "__main__":
    main()
