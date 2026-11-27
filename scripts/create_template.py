
import argparse
from pathlib import Path

import cv2

from loguru import logger


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--source",
        required=True,
        help="Imagem de origem",
    )

    parser.add_argument(
        "--name",
        required=True,
        help="Nome do template",
    )

    args = parser.parse_args()

    source = Path(args.source)
    destination = Path("assets/templates") / args.name

    image = cv2.imread(str(source))

    if image is None:
        raise RuntimeError(
            f"Imagem não encontrada: {source}"
        )

    height, width = image.shape[:2]

    scale = min(
        1.0,
        1400 / width,
        850 / height,
    )

    preview = cv2.resize(
        image,
        None,
        fx=scale,
        fy=scale,
        interpolation=cv2.INTER_AREA,
    )

    window_name = "Selecione o elemento e pressione ENTER"

    x, y, w, h = cv2.selectROI(
        window_name,
        preview,
        showCrosshair=True,
        fromCenter=False,
    )

    cv2.destroyAllWindows()

    if w == 0 or h == 0:
        logger.warning("Seleção cancelada")
        return

    left = round(x / scale)
    top = round(y / scale)
    right = round((x + w) / scale)
    bottom = round((y + h) / scale)

    template = image[top:bottom, left:right]

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not cv2.imwrite(str(destination), template):
        raise RuntimeError(
            "Não foi possível salvar o template"
        )

    logger.success(
        f"Template criado: {destination}"
    )

    logger.info(
        f"Dimensões: {right - left}x{bottom - top}"
    )


if __name__ == "__main__":
    main()
