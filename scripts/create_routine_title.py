import argparse
from pathlib import Path

import cv2

from loguru import logger


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--routine",
        required=True,
        choices=["552", "507", "506"],
    )

    args = parser.parse_args()

    directory = (
        Path("storage/screenshots/routines")
        / args.routine
    )

    files = sorted(
        directory.glob(
            f"routine_{args.routine}_*.png"
        ),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )

    if not files:
        raise FileNotFoundError(
            "Nenhuma captura encontrada"
        )

    image = cv2.imread(str(files[0]))

    if image is None:
        raise RuntimeError("Imagem inválida")

    logger.info(
        f"Imagem utilizada: {files[0]}"
    )

    x, y, width, height = cv2.selectROI(
        "Selecione somente o titulo da rotina",
        image,
        showCrosshair=True,
        fromCenter=False,
    )

    cv2.destroyAllWindows()

    if width <= 0 or height <= 0:
        raise RuntimeError("Recorte cancelado")

    template = image[
        y:y + height,
        x:x + width,
    ]

    destination = (
        Path("assets/templates/routines")
        / args.routine
        / "title.png"
    )

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not cv2.imwrite(
        str(destination),
        template,
    ):
        raise RuntimeError(
            "Falha ao salvar template"
        )

    logger.success(
        f"Template criado: {destination}"
    )

    logger.info(
        f"Dimensões: {width}x{height}"
    )


if __name__ == "__main__":
    main()