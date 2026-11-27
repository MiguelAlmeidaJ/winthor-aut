
from pathlib import Path

import cv2

from loguru import logger


SOURCE = Path(
    "storage/screenshots/portal_icon_region.png"
)

DESTINATION = Path(
    "assets/templates/portal"
)


def main():

    image = cv2.imread(str(SOURCE))

    if image is None:
        raise RuntimeError(
            f"Imagem não encontrada: {SOURCE}"
        )

    height, width = image.shape[:2]

    logger.info(
        f"Imagem original: {width}x{height}"
    )

    if (width, height) != (115, 113):
        raise RuntimeError(
            "Dimensões inesperadas da captura"
        )

    DESTINATION.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Recorte do símbolo.
    symbol = image[
        18:65,
        39:88,
    ]

    # Recorte do texto WinThor.
    label = image[
        65:85,
        28:98,
    ]

    templates = {
        "symbol_winthor.png": symbol,
        "label_winthor.png": label,
    }

    for filename, template in templates.items():

        destination = DESTINATION / filename

        if not cv2.imwrite(
            str(destination),
            template,
        ):
            raise RuntimeError(
                f"Falha ao salvar {destination}"
            )

        h, w = template.shape[:2]

        logger.success(
            f"Template criado: {destination} "
            f"| {w}x{h}"
        )


if __name__ == "__main__":
    main()
