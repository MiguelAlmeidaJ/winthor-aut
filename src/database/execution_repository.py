
from datetime import date, datetime, timezone

from loguru import logger

from src.database.connection import get_connection
from src.services.scheduler import Scheduler
from src.routines.routine_507 import Routine507


class ExecutionRepository:

    def __init__(self, db_path=None):
        self.db_path = db_path

    def build_operations(self, routine_code):

        if routine_code == "507":

            return [
                {
                    "operation_code": op.operation_id,
                    "description": op.description,
                    "tab_name": op.tab,
                    "option_code": op.option,
                    "branch_code": op.branch,
                    "month_reference": op.month,
                }

                for op in Routine507().build_plan()
            ]

        descriptions = {
            "552": "Atualização semanal",
            "506": "Atualização mensal",
        }

        return [
            {
                "operation_code": (
                    f"{routine_code}-EXECUTE"
                ),
                "description": (
                    descriptions[routine_code]
                ),
                "tab_name": "Opções",
                "option_code": None,
                "branch_code": None,
                "month_reference": None,
            }
        ]

    def create_batch(self, execution_date: date):

        routines = Scheduler.get_routines(
            execution_date
        )

        if not routines:

            logger.info(
                "Nenhuma rotina programada para "
                f"{execution_date}"
            )

            return None

        date_value = execution_date.isoformat()

        scheduled_at = datetime.combine(
            execution_date,
            Scheduler.EXECUTION_TIME,
        ).isoformat()

        with get_connection(
            self.db_path
        ) as connection:

            connection.execute("BEGIN IMMEDIATE")

            existing = connection.execute(
                """
                SELECT id
                FROM execution_batches
                WHERE execution_date = ?
                """,
                (date_value,),
            ).fetchone()

            if existing:

                logger.warning(
                    "Lote já existente: "
                    f"{existing['id']}"
                )

                return existing["id"]

            cursor = connection.execute(
                """
                INSERT INTO execution_batches (
                    execution_date,
                    scheduled_at,
                    status
                )
                VALUES (?, ?, 'pending')
                """,
                (
                    date_value,
                    scheduled_at,
                ),
            )

            batch_id = cursor.lastrowid

            for order, routine_code in enumerate(
                routines,
                start=1,
            ):

                cursor = connection.execute(
                    """
                    INSERT INTO routine_executions (
                        batch_id,
                        routine_code,
                        execution_order,
                        status
                    )
                    VALUES (?, ?, ?, 'pending')
                    """,
                    (
                        batch_id,
                        routine_code,
                        order,
                    ),
                )

                routine_id = cursor.lastrowid

                operations = self.build_operations(
                    routine_code
                )

                for op_order, operation in enumerate(
                    operations,
                    start=1,
                ):

                    connection.execute(
                        """
                        INSERT INTO operation_executions (
                            routine_execution_id,
                            operation_code,
                            execution_order,
                            description,
                            tab_name,
                            option_code,
                            branch_code,
                            month_reference,
                            status
                        )
                        VALUES (
                            ?, ?, ?, ?, ?, ?, ?, ?,
                            'pending'
                        )
                        """,
                        (
                            routine_id,
                            operation["operation_code"],
                            op_order,
                            operation["description"],
                            operation["tab_name"],
                            operation["option_code"],
                            operation["branch_code"],
                            operation["month_reference"],
                        ),
                    )

            logger.success(
                f"Lote criado: {batch_id} | "
                f"Data: {date_value} | "
                f"Rotinas: {' -> '.join(routines)}"
            )

            return batch_id

    def get_batch(self, batch_id):

        with get_connection(
            self.db_path
        ) as connection:

            row = connection.execute(
                """
                SELECT *
                FROM execution_batches
                WHERE id = ?
                """,
                (batch_id,),
            ).fetchone()

            return dict(row) if row else None

    def get_routines(self, batch_id):

        with get_connection(
            self.db_path
        ) as connection:

            rows = connection.execute(
                """
                SELECT *
                FROM routine_executions
                WHERE batch_id = ?
                ORDER BY execution_order
                """,
                (batch_id,),
            ).fetchall()

            return [dict(row) for row in rows]

    def get_operations(self, routine_id):

        with get_connection(
            self.db_path
        ) as connection:

            rows = connection.execute(
                """
                SELECT *
                FROM operation_executions
                WHERE routine_execution_id = ?
                ORDER BY execution_order
                """,
                (routine_id,),
            ).fetchall()

            return [dict(row) for row in rows]

    def claim_batch(self, batch_id):

        now = datetime.now(
            timezone.utc
        ).isoformat()

        with get_connection(
            self.db_path
        ) as connection:

            connection.execute("BEGIN IMMEDIATE")

            cursor = connection.execute(
                """
                UPDATE execution_batches
                SET
                    status = 'running',
                    started_at = ?
                WHERE id = ?
                    AND status = 'pending'
                    AND NOT EXISTS (
                        SELECT 1
                        FROM execution_batches
                        WHERE status IN (
                            'running',
                            'uncertain'
                        )
                    )
                """,
                (
                    now,
                    batch_id,
                ),
            )

            return cursor.rowcount == 1


    def _transition(
        self,
        table,
        record_id,
        expected,
        target,
        error_message=None,
    ):
        allowed_tables = {
            "execution_batches",
            "routine_executions",
            "operation_executions",
        }

        allowed_transitions = {
            ("pending", "running"),
            ("pending", "blocked"),
            ("running", "success"),
            ("running", "failed"),
            ("running", "uncertain"),
        }

        if table not in allowed_tables:
            raise ValueError("Tabela inválida")

        if (expected, target) not in allowed_transitions:
            raise ValueError(
                f"Transição inválida: {expected} -> {target}"
            )

        now = datetime.now(timezone.utc).isoformat()

        with get_connection(self.db_path) as connection:

            connection.execute("BEGIN IMMEDIATE")

            if target == "running":

                cursor = connection.execute(
                    f"""
                    UPDATE {table}
                    SET status = ?,
                        started_at = ?
                    WHERE id = ?
                        AND status = ?
                    """,
                    (target, now, record_id, expected),
                )

            else:

                cursor = connection.execute(
                    f"""
                    UPDATE {table}
                    SET status = ?,
                        finished_at = ?,
                        error_message = ?
                    WHERE id = ?
                        AND status = ?
                    """,
                    (
                        target,
                        now,
                        error_message,
                        record_id,
                        expected,
                    ),
                )

            if cursor.rowcount != 1:
                raise RuntimeError(
                    f"Transição recusada: "
                    f"{table}/{record_id} | "
                    f"{expected} -> {target}"
                )

    def start_routine(self, routine_id):

        self._transition(
            "routine_executions",
            routine_id,
            "pending",
            "running",
        )

    def finish_routine(
        self,
        routine_id,
        status,
        error_message=None,
    ):

        self._transition(
            "routine_executions",
            routine_id,
            "running",
            status,
            error_message,
        )

    def start_operation(self, operation_id):

        self._transition(
            "operation_executions",
            operation_id,
            "pending",
            "running",
        )

    def finish_operation(
        self,
        operation_id,
        status,
        error_message=None,
    ):

        self._transition(
            "operation_executions",
            operation_id,
            "running",
            status,
            error_message,
        )

    def finish_batch(
        self,
        batch_id,
        status,
        error_message=None,
    ):

        self._transition(
            "execution_batches",
            batch_id,
            "running",
            status,
            error_message,
        )

    def abort_batch(
        self,
        batch_id,
        status,
        error_message,
    ):

        if status not in ("failed", "uncertain"):
            raise ValueError("Estado final inválido")

        now = datetime.now(timezone.utc).isoformat()

        with get_connection(self.db_path) as connection:

            connection.execute("BEGIN IMMEDIATE")

            # Finaliza o lote ativo.
            cursor = connection.execute(
                """
                UPDATE execution_batches
                SET status = ?,
                    finished_at = ?,
                    error_message = ?
                WHERE id = ?
                    AND status = 'running'
                """,
                (status, now, error_message, batch_id),
            )

            if cursor.rowcount != 1:
                raise RuntimeError("Lote não está ativo")

            # Finaliza operações que estavam em execução.
            connection.execute(
                """
                UPDATE operation_executions
                SET status = ?,
                    finished_at = ?,
                    error_message = ?
                WHERE status = 'running'
                    AND routine_execution_id IN (
                        SELECT id
                        FROM routine_executions
                        WHERE batch_id = ?
                    )
                """,
                (status, now, error_message, batch_id),
            )

            # Bloqueia operações ainda não iniciadas.
            connection.execute(
                """
                UPDATE operation_executions
                SET status = 'blocked',
                    finished_at = ?,
                    error_message = ?
                WHERE status = 'pending'
                    AND routine_execution_id IN (
                        SELECT id
                        FROM routine_executions
                        WHERE batch_id = ?
                    )
                """,
                (now, error_message, batch_id),
            )

            # Finaliza a rotina ativa.
            connection.execute(
                """
                UPDATE routine_executions
                SET status = ?,
                    finished_at = ?,
                    error_message = ?
                WHERE batch_id = ?
                    AND status = 'running'
                """,
                (status, now, error_message, batch_id),
            )

            # Bloqueia as rotinas dependentes.
            connection.execute(
                """
                UPDATE routine_executions
                SET status = 'blocked',
                    finished_at = ?,
                    error_message = ?
                WHERE batch_id = ?
                    AND status = 'pending'
                """,
                (now, error_message, batch_id),
            )
