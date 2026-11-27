
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from loguru import logger

from src.database.migrations import migrate

from src.database.execution_repository import (
    ExecutionRepository,
)


def main():

    with TemporaryDirectory() as directory:

        db_path = (
            Path(directory)
            / "test_worker.db"
        )

        migrate(db_path)

        repository = ExecutionRepository(
            db_path=db_path
        )

        cases = [
            (
                date(2026, 11, 27),
                [],
                0,
            ),
            (
                date(2026, 11, 30),
                ["552", "507"],
                13,
            ),
            (
                date(2026, 12, 1),
                ["506"],
                1,
            ),
            (
                date(2027, 2, 1),
                ["552", "507", "506"],
                14,
            ),
        ]

        batch_ids = []

        for execution_date, expected, total in cases:

            batch_id = repository.create_batch(
                execution_date
            )

            if not expected:

                assert batch_id is None
                continue

            batch_ids.append(batch_id)

            routines = repository.get_routines(
                batch_id
            )

            actual = [
                routine["routine_code"]
                for routine in routines
            ]

            assert actual == expected

            operations_count = 0

            logger.info("=" * 60)

            logger.info(
                f"Lote: {batch_id} | "
                f"Data: {execution_date}"
            )

            for routine in routines:

                operations = (
                    repository.get_operations(
                        routine["id"]
                    )
                )

                operations_count += len(operations)

                logger.info(
                    f"Rotina {routine['routine_code']} | "
                    f"Operações: {len(operations)}"
                )

                for operation in operations:

                    logger.info(
                        f"  {operation['operation_code']} "
                        f"| {operation['status']}"
                    )

            assert operations_count == total

            logger.success(
                f"Total validado: "
                f"{operations_count} operações"
            )

            duplicate_id = repository.create_batch(
                execution_date
            )

            assert duplicate_id == batch_id

            logger.success(
                "Proteção contra duplicidade validada"
            )

        # Reserva exclusiva de execução.

        first_batch = batch_ids[0]

        assert repository.claim_batch(
            first_batch
        ) is True

        assert repository.claim_batch(
            first_batch
        ) is False

        assert repository.claim_batch(
            batch_ids[1]
        ) is False

        logger.success(
            "Proteção contra concorrência validada"
        )

        logger.success(
            "Todos os testes do banco foram concluídos"
        )


if __name__ == "__main__":
    main()
