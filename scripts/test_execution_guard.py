
from datetime import datetime
from zoneinfo import ZoneInfo

from loguru import logger

from src.services.execution_guard import (
    ExecutionGuard,
)


def main():

    timezone = ZoneInfo(
        "America/Sao_Paulo"
    )

    guard = ExecutionGuard(
        tolerance_minutes=5
    )

    cases = [
        (
            "2026-11-30 02:59",
            False,
            ("552", "507"),
        ),
        (
            "2026-11-30 03:00",
            True,
            ("552", "507"),
        ),
        (
            "2026-11-30 03:04",
            True,
            ("552", "507"),
        ),
        (
            "2026-11-30 03:05",
            False,
            ("552", "507"),
        ),
        (
            "2026-11-30 14:00",
            False,
            ("552", "507"),
        ),
        (
            "2026-12-01 03:00",
            True,
            ("506",),
        ),
        (
            "2026-12-02 03:00",
            False,
            (),
        ),
        (
            "2027-02-01 03:00",
            True,
            ("552", "507", "506"),
        ),
    ]

    for value, expected, routines in cases:

        now = datetime.strptime(
            value,
            "%Y-%m-%d %H:%M",
        ).replace(
            tzinfo=timezone
        )

        result = guard.evaluate(now)

        assert result.allowed == expected, (
            f"Autorização incorreta: {value}"
        )

        assert result.routines == routines

        state = (
            "AUTORIZADO"
            if result.allowed
            else "BLOQUEADO"
        )

        logger.success(
            f"{value} | {state} | "
            f"{result.reason} | "
            f"{' -> '.join(result.routines) or '-'}"
        )

    # Validação de conversão UTC para Brasília.

    utc_now = datetime(
        2026, 11, 30, 6, 0,
        tzinfo=ZoneInfo("UTC"),
    )

    result = guard.evaluate(utc_now)

    assert result.allowed is True

    assert result.routines == (
        "552", "507"
    )

    logger.success(
        "Conversão de fuso horário validada"
    )

    # Recusa datas sem fuso horário.

    try:

        guard.evaluate(
            datetime(2026, 11, 30, 3, 0)
        )

    except ValueError:

        logger.success(
            "Data sem fuso horário recusada"
        )

    else:

        raise AssertionError(
            "Data sem fuso aceita indevidamente"
        )

    logger.success(
        "Todos os testes de autorização passaram"
    )


if __name__ == "__main__":
    main()
