
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import argparse

from loguru import logger
from src.core.portal import PortalClient


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--execute",
        action="store_true",
    )

    args = parser.parse_args()

    portal = PortalClient(
        dry_run=not args.execute
    )

    portal.attach()

    windows = [
        window
        for window in portal.controller.get_windows()
        if window.pid == portal.window.pid
        and window.handle != portal.window.handle
    ]

    if windows:
        raise RuntimeError(
            "Existem outras janelas abertas"
        )

    portal.normalize_icon_selection()

    region = portal.get_winthor_icon_region()

    logger.info(
        f"Região de busca: {region}"
    )

    portal.vision.save_screenshot(
        "portal_icon_normalized.png",
        region=region,
    )

    for template in (
        "portal/icon_winthor_normal.png",
        "portal/icon_winthor.png",
    ):

        match = portal.vision.find(
            template,
            region=region,
            confidence=0.50,
        )

        if match is None:
            logger.warning(
                f"Template não encontrado: {template}"
            )
            continue

        logger.info(
            f"Template: {template}"
        )

        logger.info(
            f"Confiança: {match.confidence:.2%}"
        )

        logger.info(
            f"Centro: {match.center}"
        )

    logger.success(
        "Teste de normalização concluído"
    )


if __name__ == "__main__":
    main()
