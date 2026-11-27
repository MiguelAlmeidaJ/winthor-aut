
from datetime import date

from loguru import logger
from src.services.scheduler import Scheduler


def main():

    cases = [
        (date(2026, 11, 27), []),
        (date(2026, 11, 30), ["552", "507"]),
        (date(2026, 12, 1), ["506"]),
        (date(2026, 12, 7), ["552", "507"]),
        (date(2027, 1, 1), ["506"]),
        (date(2027, 2, 1), ["552", "507", "506"]),
        (date(2027, 3, 1), ["552", "507", "506"]),
        (date(2027, 3, 2), []),
    ]

    for execution_date, expected in cases:

        routines = Scheduler.get_routines(
            execution_date
        )

        assert routines == expected, (
            f"Agendamento incorreto: {execution_date}"
        )

        sequence = (
            " -> ".join(routines)
            if routines
            else "Nenhuma execução"
        )

        logger.success(
            f"{execution_date:%d/%m/%Y} | "
            f"03:00 | {sequence}"
        )

    logger.success(
        "Todas as regras de agendamento foram validadas"
    )


if __name__ == "__main__":
    main()
