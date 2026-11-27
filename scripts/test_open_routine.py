
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import argparse

from loguru import logger
from src.core.winthor import WinThorClient


def main():
    parser = argparse.ArgumentParser(
        description="Teste de abertura e encerramento de rotinas"
    )

    parser.add_argument(
        "--routine",
        default="335",
        help="Código da rotina",
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Permitir interação real com o WinThor",
    )

    parser.add_argument(
        "--close",
        action="store_true",
        help="Encerrar a rotina após a abertura",
    )

    args = parser.parse_args()

    if args.execute and args.routine != "335":
        parser.error(
            "Somente a rotina 335 está autorizada "
            "para testes reais nesta etapa."
        )

    client = WinThorClient(
        dry_run=not args.execute,
    )

    logger.info(
        f"Modo: {'REAL' if args.execute else 'SIMULAÇÃO'}"
    )

    logger.info(
        f"Rotina: {args.routine}"
    )

    logger.info(
        f"Encerramento automático: "
        f"{'SIM' if args.close else 'NÃO'}"
    )

    try:
        client.attach()

        previous_handles = {
            window.handle
            for window in client.controller.get_windows()
        }

        client.open_routine(args.routine)

        if not args.execute:
            if args.close:
                logger.info(
                    "[DRY-RUN] Encerramento previsto"
                )

            logger.success("Simulação concluída")
            return

        routine = client.wait_for_routine_window(
            previous_handles=previous_handles,
            routine_code=args.routine,
            timeout=60,
        )

        logger.success(
            f"Rotina identificada: {routine.title}"
        )

        logger.info(f"PID: {routine.pid}")
        logger.info(f"Handle: {routine.handle}")

        if args.close:
            client.close_routine(
                routine,
                timeout=30,
            )
        else:
            logger.info("Rotina mantida aberta")

        logger.success(
            "Teste concluído com sucesso"
        )

    except Exception:
        logger.exception(
            "Falha durante o teste"
        )

        try:
            client.vision.save_screenshot(
                "routine_error.png"
            )
        except Exception:
            logger.exception(
                "Falha ao salvar evidência"
            )

        raise


if __name__ == "__main__":
    main()
