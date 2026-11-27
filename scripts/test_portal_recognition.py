
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

from loguru import logger

from src.core.portal import PortalClient


def main():

    portal = PortalClient(
        dry_run=True
    )

    portal.attach()

    region = (
        portal.get_winthor_icon_region()
    )

    symbol = portal.wait_for_winthor_icon(
        region=region,
        timeout=10,
    )

    logger.info(
        f"Coordenada validada: {symbol.center}"
    )

    logger.success(
        "Reconhecimento aprovado. "
        "Nenhum clique de abertura realizado."
    )


if __name__ == "__main__":
    main()
