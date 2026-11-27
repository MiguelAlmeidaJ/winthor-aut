
from loguru import logger

from src.routines.routine_507 import Routine507


def main():

    routine = Routine507()

    operations = routine.build_plan()

    logger.info(
        f"Rotina: {routine.CODE} - {routine.NAME}"
    )

    logger.info(
        f"Total de operações: {len(operations)}"
    )

    expected = [
        (1, 1, 0),
        (1, 2, 0),
        (1, 1, 1),
        (1, 2, 1),
        (1, 1, 2),
        (1, 2, 2),
        (1, 1, 3),
        (1, 2, 3),
        (4, 1, None),
        (4, 2, None),
        (14, 1, None),
        (14, 2, None),
    ]

    actual = [
        (
            operation.option,
            operation.branch,
            operation.month,
        )
        for operation in operations
    ]

    assert len(operations) == 12, (
        "Quantidade de operações incorreta"
    )

    assert actual == expected, (
        "Ordem das operações inválida"
    )

    assert len({
        operation.operation_id
        for operation in operations
    }) == 12, (
        "Identificadores duplicados"
    )

    for index, operation in enumerate(
        operations,
        start=1,
    ):

        month = (
            f"Mês {operation.month}"
            if operation.month is not None
            else "-"
        )

        logger.info(
            f"[DRY-RUN] "
            f"{index:02d}/{len(operations)} | "
            f"{operation.operation_id} | "
            f"Aba: {operation.tab} | "
            f"Opção: {operation.option} | "
            f"Filial: {operation.branch} | "
            f"Período: {month}"
        )

    logger.success(
        "Plano validado com sucesso. "
        "Nenhuma operação realizada no ERP."
    )


if __name__ == "__main__":
    main()
