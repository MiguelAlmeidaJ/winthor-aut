
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

from loguru import logger

from src.core.portal import PortalClient


def main():

    portal = PortalClient(dry_run=True)

    portal.attach()

    portal_region = portal.get_region()

    if portal_region != (0, 0, 1920, 1030):

        raise RuntimeError(
            f"Região do portal inesperada: {portal_region}"
        )

    region = portal.get_winthor_icon_region()

    logger.info(
        f"Região de busca: {region}"
    )

    symbol = portal.vision.find(
        "portal/symbol_winthor.png",
        region=region,
        confidence=0.98,
    )

    label = portal.vision.find(
        "portal/label_winthor.png",
        region=region,
        confidence=0.80,
    )

    if symbol is None:
        raise RuntimeError(
            "Símbolo não reconhecido"
        )

    if label is None:
        raise RuntimeError(
            "Texto não reconhecido"
        )

    sx, sy = symbol.center
    lx, ly = label.center

    horizontal = abs(sx - lx)
    vertical = ly - sy

    left, top, width, height = region

    relative_x = sx - left
    relative_y = sy - top

    logger.info(
        f"Símbolo: {symbol.confidence:.2%} "
        f"| Centro: {symbol.center}"
    )

    logger.info(
        f"Texto: {label.confidence:.2%} "
        f"| Centro: {label.center}"
    )

    logger.info(
        f"Desalinhamento horizontal: {horizontal}px"
    )

    logger.info(
        f"Distância vertical: {vertical}px"
    )

    logger.info(
        f"Posição relativa do símbolo: "
        f"({relative_x}, {relative_y})"
    )

    validations = {
        "Alinhamento horizontal": horizontal <= 6,

        "Distância vertical": 30 <= vertical <= 38,

        "Posição horizontal": 57 <= relative_x <= 69,

        "Posição vertical": 35 <= relative_y <= 47,
    }

    for name, valid in validations.items():

        if not valid:

            logger.error(
                f"Validação recusada: {name}"
            )

            raise RuntimeError(
                f"Validação geométrica inválida: {name}"
            )

        logger.success(
            f"Validação aprovada: {name}"
        )

    portal.input.assert_focus()

    logger.success(
        "Reconhecimento visual e geométrico validado"
    )

    logger.info(
        f"Coordenada candidata: {symbol.center}"
    )

    logger.success(
        "Diagnóstico concluído. "
        "Nenhum clique realizado."
    )


if __name__ == "__main__":
    main()
