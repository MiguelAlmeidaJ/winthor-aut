
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import argparse

from loguru import logger

from src.core.authentication import CloudAuthentication


def main():
    parser = argparse.ArgumentParser(
        description="Teste de autenticação TOTVS Cloud"
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Permitir autenticação real",
    )

    parser.add_argument(
        "--start",
        action="store_true",
        help="Iniciar o App Controller",
    )

    args = parser.parse_args()

    logger.info(
        f"Modo: {'REAL' if args.execute else 'SIMULAÇÃO'}"
    )

    authentication = CloudAuthentication(
        dry_run=not args.execute,
    )

    try:
        if args.start:
            authentication.controller.start()

        portal = authentication.login()

        if portal:
            logger.success("Portal localizado")
            logger.info(f"Handle: {portal.handle}")

        logger.success("Teste concluído")

    except Exception as error:
        logger.error(
            f"Falha na autenticação: {type(error).__name__}"
        )

        raise SystemExit(1)


if __name__ == "__main__":
    main()
