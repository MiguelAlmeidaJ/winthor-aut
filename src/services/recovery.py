
from loguru import logger

from src.database.connection import get_connection
from src.database.execution_repository import (
    ExecutionRepository,
)


class RecoveryService:

    def __init__(
        self,
        repository: ExecutionRepository,
    ):
        self.repository = repository

    def inspect(self) -> list[dict]:

        with get_connection(
            self.repository.db_path
        ) as connection:

            rows = connection.execute(
                """
                SELECT *
                FROM execution_batches
                WHERE status IN (
                    'running',
                    'uncertain'
                )
                ORDER BY execution_date
                """
            ).fetchall()

            return [dict(row) for row in rows]

    def has_unresolved_batches(self) -> bool:

        return bool(self.inspect())

    def recover_interrupted_batches(
        self,
        *,
        exclusive_access: bool = False,
    ) -> list[int]:

        if not exclusive_access:
            raise RuntimeError(
                "Recuperação exige acesso exclusivo "
                "ao worker"
            )

        recovered = []

        batches = self.inspect()

        for batch in batches:

            batch_id = batch["id"]

            if batch["status"] == "uncertain":

                logger.warning(
                    f"Lote {batch_id} permanece "
                    "aguardando verificação manual"
                )

                continue

            logger.warning(
                f"Lote interrompido: {batch_id}"
            )

            self.repository.abort_batch(
                batch_id=batch_id,
                status="uncertain",
                error_message=(
                    "Execução interrompida antes "
                    "da confirmação do resultado"
                ),
            )

            recovered.append(batch_id)

            logger.warning(
                f"Lote {batch_id} convertido "
                "para UNCERTAIN"
            )

        if not batches:

            logger.success(
                "Nenhuma execução interrompida"
            )

        return recovered
