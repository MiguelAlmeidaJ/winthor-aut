
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import argparse
import time

from loguru import logger
from src.core.vision import VisionEngine


def main():
    parser = argparse.ArgumentParser(
        description="Captura de tela com temporizador"
    )

    parser.add_argument(
        "--name",
        required=True,
        help="Nome da imagem",
    )

    parser.add_argument(
        "--delay",
        type=int,
        default=5,
        help="Tempo de espera em segundos",
    )

    args = parser.parse_args()

    vision = VisionEngine()

    logger.info(
        "Posicione a aplicação na tela desejada"
    )

    for remaining in range(args.delay, 0, -1):
        print(f"Capturando em {remaining}s...")
        time.sleep(1)

    filename = args.name

    if not filename.endswith(".png"):
        filename += ".png"

    path = vision.save_screenshot(filename)

    logger.success(f"Captura concluída: {path}")


if __name__ == "__main__":
    main()
