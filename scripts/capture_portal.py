
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import time

from loguru import logger

from src.core.app_controller import AppController
from src.core.authentication import CloudAuthentication
from src.core.vision import VisionEngine
from src.core.input_controller import InputController


def main():
    controller = AppController()
    vision = VisionEngine()
    authentication = CloudAuthentication()

    windows = [
        window
        for window in controller.get_windows()
        if window.title.casefold().startswith(
            "totvs cloud - linha winthor -"
        )
    ]

    if len(windows) != 1:
        raise RuntimeError(
            "Portal não identificado de forma inequívoca"
        )

    portal = windows[0]

    controller.focus(portal.handle)

    time.sleep(1)

    input_controller = InputController(
        vision=vision,
        target_handle=portal.handle,
        dry_run=True,
    )

    input_controller.assert_focus()

    region = authentication.get_region(
        portal.handle
    )

    vision.save_screenshot(
        "portal_main.png",
        region=region,
    )

    logger.success("Captura do portal concluída")


if __name__ == "__main__":
    main()
