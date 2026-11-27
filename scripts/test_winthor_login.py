
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import argparse
import sys

from loguru import logger

from src.core.winthor_authentication import (
    WinThorAuthentication,
)


def main():
    logger.remove()

    logger.add(
        sys.stderr,
        level="DEBUG",
        diagnose=False,
        backtrace=False,
    )

    parser = argparse.ArgumentParser(
        description="Teste de autenticação interna WinThor"
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Permitir autenticação real",
    )

    args = parser.parse_args()

    logger.info(
        f"Modo: {'REAL' if args.execute else 'SIMULAÇÃO'}"
    )

    authentication = WinThorAuthentication(
        dry_run=not args.execute,
    )

    try:
        authentication.attach()

        client = authentication.login()

        if client:
            logger.success(
                "Sessão do WinThor pronta para uso"
            )

            logger.info(
                f"Janela principal: {client.window.title}"
            )

        logger.success("Teste concluído")

    except Exception as error:
        logger.error(
            f"Falha na autenticação: "
            f"{type(error).__name__}"
        )

        raise SystemExit(1)


if __name__ == "__main__":
    main()
