
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import argparse

from loguru import logger
from src.core.portal import PortalClient


def main():
    parser = argparse.ArgumentParser(
        description="Teste de desconexão TOTVS Cloud"
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Permitir desconexão real",
    )

    args = parser.parse_args()

    logger.info(
        f"Modo: {'REAL' if args.execute else 'SIMULAÇÃO'}"
    )

    portal = PortalClient(
        dry_run=not args.execute
    )

    try:
        portal.attach()
        portal.disconnect()

        logger.success(
            "Teste concluído com sucesso"
        )

    except Exception:
        logger.exception(
            "Falha durante a desconexão"
        )
        raise SystemExit(1)


if __name__ == "__main__":
    main()
