
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from loguru import logger

from src.database.migrations import migrate
from src.database.execution_repository import (
    ExecutionRepository,
)
from src.routines.executor import SimulatedExecutor
from src.services.routine_engine import RoutineEngine


def run_scenario(
    name,
    expected_batch,
    expected_routines,
    expected_count,
    fail_at=None,
    uncertain_at=None,
):

    logger.info("=" * 65)
    logger.info(f"CENÁRIO: {name}")
    logger.info("=" * 65)

    with TemporaryDirectory() as directory:

        db_path = Path(directory) / "test_engine.db"

        migrate(db_path)

        repository = ExecutionRepository(
            db_path=db_path
        )

        batch_id = repository.create_batch(
            date(2027, 2, 1)
        )

        executor = SimulatedExecutor(
            fail_at=fail_at,
            uncertain_at=uncertain_at,
        )

        engine = RoutineEngine(
            repository=repository,
            executor=executor,
        )

        result = engine.execute_batch(batch_id)

        batch = repository.get_batch(batch_id)

        routines = repository.get_routines(batch_id)

        actual_routines = {
            routine["routine_code"]: routine["status"]
            for routine in routines
        }

        assert batch["status"] == expected_batch

        assert actual_routines == expected_routines

        assert len(
            executor.executed_operations
        ) == expected_count

        assert result == (expected_batch == "success")

        all_operations = []

        for routine in routines:

            operations = repository.get_operations(
                routine["id"]
            )

            all_operations.extend(operations)

            logger.info(
                f"Rotina {routine['routine_code']} | "
                f"{routine['status']}"
            )

            for operation in operations:

                logger.info(
                    f"  {operation['operation_code']} | "
                    f"{operation['status']}"
                )

        # Nenhuma operação pode ficar ativa ou pendente
        # após a finalização do lote.
        assert all(
            op["status"] not in ("pending", "running")
            for op in all_operations
        )

        # Confere individualmente os estados das operações.
        for index, operation in enumerate(all_operations):

            if expected_batch == "success":
                expected_status = "success"

            elif index < expected_count - 1:
                expected_status = "success"

            elif index == expected_count - 1:
                expected_status = expected_batch

            else:
                expected_status = "blocked"

            assert operation["status"] == expected_status

        # Não permite repetir um lote já processado.
        assert engine.execute_batch(batch_id) is False

        assert len(
            executor.executed_operations
        ) == expected_count

        # Resultado incerto deve bloquear novos lotes.
        if expected_batch == "uncertain":

            next_batch = repository.create_batch(
                date(2027, 2, 8)
            )

            assert repository.claim_batch(
                next_batch
            ) is False

            logger.success(
                "Bloqueio por resultado incerto validado"
            )

        logger.success(
            f"Cenário aprovado: {name}"
        )


def main():

    run_scenario(
        name="Execução completa",
        expected_batch="success",
        expected_routines={
            "552": "success",
            "507": "success",
            "506": "success",
        },
        expected_count=14,
    )

    run_scenario(
        name="Falha na rotina 552",
        expected_batch="failed",
        expected_routines={
            "552": "failed",
            "507": "blocked",
            "506": "blocked",
        },
        expected_count=1,
        fail_at="552-EXECUTE",
    )

    run_scenario(
        name="Falha na oitava operação da 507",
        expected_batch="failed",
        expected_routines={
            "552": "success",
            "507": "failed",
            "506": "blocked",
        },
        expected_count=9,
        fail_at="507-01-F2-M3",
    )

    run_scenario(
        name="Resultado incerto na rotina 507",
        expected_batch="uncertain",
        expected_routines={
            "552": "success",
            "507": "uncertain",
            "506": "blocked",
        },
        expected_count=12,
        uncertain_at="507-14-F1",
    )

    logger.success(
        "Todos os cenários do RoutineEngine "
        "foram validados"
    )


if __name__ == "__main__":
    main()
