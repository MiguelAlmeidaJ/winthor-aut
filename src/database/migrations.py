
from loguru import logger

from src.database.connection import get_connection


def migrate(db_path=None):

    with get_connection(db_path) as connection:

        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS execution_batches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                execution_date TEXT NOT NULL UNIQUE,
                scheduled_at TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN (
                        'pending',
                        'running',
                        'success',
                        'failed',
                        'blocked',
                        'uncertain'
                    )),

                started_at TEXT,
                finished_at TEXT,
                error_message TEXT,

                created_at TEXT NOT NULL
                    DEFAULT CURRENT_TIMESTAMP
            );


            CREATE TABLE IF NOT EXISTS routine_executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                batch_id INTEGER NOT NULL,

                routine_code TEXT NOT NULL,
                execution_order INTEGER NOT NULL,

                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN (
                        'pending',
                        'running',
                        'success',
                        'failed',
                        'blocked',
                        'uncertain'
                    )),

                started_at TEXT,
                finished_at TEXT,
                error_message TEXT,

                FOREIGN KEY(batch_id)
                    REFERENCES execution_batches(id),

                UNIQUE(batch_id, routine_code),
                UNIQUE(batch_id, execution_order)
            );


            CREATE TABLE IF NOT EXISTS operation_executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                routine_execution_id INTEGER NOT NULL,

                operation_code TEXT NOT NULL,
                execution_order INTEGER NOT NULL,

                description TEXT NOT NULL,
                tab_name TEXT,
                option_code INTEGER,
                branch_code INTEGER,
                month_reference INTEGER,

                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN (
                        'pending',
                        'running',
                        'success',
                        'failed',
                        'blocked',
                        'uncertain'
                    )),

                started_at TEXT,
                finished_at TEXT,
                error_message TEXT,

                FOREIGN KEY(routine_execution_id)
                    REFERENCES routine_executions(id),

                UNIQUE(
                    routine_execution_id,
                    operation_code
                ),

                UNIQUE(
                    routine_execution_id,
                    execution_order
                )
            );


            CREATE INDEX IF NOT EXISTS idx_batch_status
                ON execution_batches(status);


            CREATE INDEX IF NOT EXISTS idx_routine_batch
                ON routine_executions(batch_id, status);


            CREATE INDEX IF NOT EXISTS idx_operation_routine
                ON operation_executions(
                    routine_execution_id,
                    status
                );
            """
        )

    logger.success(
        "Estrutura do banco de dados inicializada"
    )


if __name__ == "__main__":
    migrate()
