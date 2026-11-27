
import sqlite3

from contextlib import contextmanager
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATABASE_PATH = (
    PROJECT_ROOT
    / "storage"
    / "database"
    / "worker.db"
)


@contextmanager
def get_connection(db_path=None):

    path = Path(db_path or DATABASE_PATH)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        str(path),
        timeout=30,
    )

    connection.row_factory = sqlite3.Row

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = FULL")
        connection.execute("PRAGMA busy_timeout = 30000")

        yield connection

        connection.commit()

    except BaseException:

        connection.rollback()
        raise

    finally:

        connection.close()
