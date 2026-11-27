
from src.routines.base import RoutineOperation


class Routine507:

    CODE = "507"
    NAME = "Atualização Eventual"

    def build_plan(self) -> list[RoutineOperation]:

        operations = []

        # Opção 1 - Recálculo do Giro de Mercadorias
        for month in range(4):

            for branch in (1, 2):

                operations.append(
                    RoutineOperation(
                        operation_id=(
                            f"507-01-F{branch}-M{month}"
                        ),
                        routine_code=self.CODE,
                        description=(
                            "Recálculo do Giro de Mercadorias"
                        ),
                        tab="Estoque",
                        option=1,
                        branch=branch,
                        month=month,
                    )
                )

        # Opção 4 - Recálculo Giro Dia
        for branch in (1, 2):

            operations.append(
                RoutineOperation(
                    operation_id=f"507-04-F{branch}",
                    routine_code=self.CODE,
                    description="Recálculo Giro Dia",
                    tab="Estoque",
                    option=4,
                    branch=branch,
                )
            )

        # Opção 14 - Recálculo do Preço de Venda
        for branch in (1, 2):

            operations.append(
                RoutineOperation(
                    operation_id=f"507-14-F{branch}",
                    routine_code=self.CODE,
                    description=(
                        "Recálculo do Preço de Venda"
                    ),
                    tab="Compras/Vendas",
                    option=14,
                    branch=branch,
                )
            )

        return operations
