import argparse
import ctypes
import time

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import win32gui

from loguru import logger

from src.core.app_controller import AppController
from src.core.instance_lock import InstanceLock

from scripts.inspect_routine import capture_window


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--routine",
        required=True,
        choices=["335", "552", "507", "506"],
    )

    args = parser.parse_args()

    with InstanceLock():

        controller = AppController()

        candidates = []

        for window in controller.get_windows():

            if not window.title.startswith(
                f"{args.routine} - "
            ):
                continue

            if not win32gui.IsWindow(
                window.handle
            ):
                continue

            left, top, right, bottom = (
                win32gui.GetWindowRect(
                    window.handle
                )
            )

            width = right - left
            height = bottom - top

            if width <= 0 or height <= 0:
                continue

            candidates.append(window)

            logger.info(
                f"Janela candidata: "
                f"{window.handle} | "
                f"{width}x{height}"
            )

        if len(candidates) != 1:

            raise RuntimeError(
                "Esperada exatamente uma janela "
                f"válida. Encontradas: {len(candidates)}"
            )

        window = candidates[0]

        controller.focus(window.handle)

        time.sleep(1)

        capture_window(
            window,
            args.routine,
        )

        logger.success(
            "Captura concluída. "
            "Nenhum processamento confirmado."
        )


if __name__ == "__main__":
    main()