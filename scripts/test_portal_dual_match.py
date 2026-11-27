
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

    region = portal.get_winthor_icon_region()

    logger.info(
        f"Região de busca: {region}"
    )

    symbol = portal.vision.find(
        "portal/symbol_winthor.png",
        region=region,
        confidence=0.90,
    )

    label = portal.vision.find(
        "portal/label_winthor.png",
        region=region,
        confidence=0.95,
    )

    if symbol is None:
        raise RuntimeError(
            "Símbolo WinThor não reconhecido"
        )

    if label is None:
        raise RuntimeError(
            "Texto WinThor não reconhecido"
        )

    symbol_x, symbol_y = symbol.center
    label_x, label_y = label.center

    logger.info(
        f"Símbolo: {symbol.confidence:.2%} "
        f"| Centro: {symbol.center}"
    )

    logger.info(
        f"Texto: {label.confidence:.2%} "
        f"| Centro: {label.center}"
    )

    horizontal_distance = abs(
        symbol_x - label_x
    )

    vertical_distance = (
        label_y - symbol_y
    )

    logger.info(
        f"Deslocamento horizontal: "
        f"{horizontal_distance}px"
    )

    logger.info(
        f"Distância vertical: "
        f"{vertical_distance}px"
    )

    if horizontal_distance > 12:
        raise RuntimeError(
            "Símbolo e texto desalinhados"
        )

    if not 15 <= vertical_distance <= 60:
        raise RuntimeError(
            "Posição relativa inválida"
        )

    logger.success(
        "Reconhecimento duplo validado"
    )

    logger.info(
        f"Coordenada candidata para clique: "
        f"{symbol.center}"
    )

    logger.success(
        "Diagnóstico concluído. "
        "Nenhum clique realizado."
    )


if __name__ == "__main__":
    main()
