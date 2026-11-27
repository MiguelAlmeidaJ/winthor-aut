import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import mss

from loguru import logger

from src.core.vision import VisionEngine


def main():

    vision = VisionEngine()

    with mss.MSS() as sct:

        for index, monitor in enumerate(
            sct.monitors[1:],
            start=1,
        ):

            region = (
                monitor["left"],
                monitor["top"],
                monitor["width"],
                monitor["height"],
            )

            image = vision.capture(region)

            height, width = image.shape[:2]

            assert width == monitor["width"]
            assert height == monitor["height"]

            assert image.shape[2] == 3

            logger.success(
                f"Monitor {index} | "
                f"{width}x{height} | "
                f"Origem: {region[:2]}"
            )

    logger.success(
        "Captura em múltiplos monitores validada"
    )


if __name__ == "__main__":
    main()