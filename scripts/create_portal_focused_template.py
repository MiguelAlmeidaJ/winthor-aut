
from pathlib import Path

import cv2

from loguru import logger


SOURCE = Path(
    "storage/screenshots/portal_icon_failure.png"
)

DESTINATION = Path(
    "assets/templates/portal/label_winthor_focused.png"
)


def main():

    image = cv2.imread(str(SOURCE))

    if image is None:
        raise RuntimeError(
            f"Imagem não encontrada: {SOURCE}"
        )

    height, width = image.shape[:2]

    if (width, height) != (115, 113):
        raise RuntimeError(
            f"Dimensões inesperadas: {width}x{height}"
        )

    # Mesmo recorte utilizado no template normal.
    label = image[65:85, 28:98]

    if label.shape[:2] != (20, 70):
        raise RuntimeError(
            "Dimensões do template inválidas"
        )

    DESTINATION.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not cv2.imwrite(
        str(DESTINATION),
        label,
    ):
        raise RuntimeError(
            "Não foi possível salvar o template"
        )

    logger.success(
        f"Template criado: {DESTINATION} | 70x20"
    )


if __name__ == "__main__":
    main()
