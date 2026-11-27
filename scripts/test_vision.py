
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import time
import win32gui
import pyautogui

from loguru import logger

from src.core.app_controller import AppController
from src.core.vision import VisionEngine


def main():
    controller = AppController()
    vision = VisionEngine()

    info = controller.get_winthor_window()

    logger.info(f"Janela: {info.title}")

    controller.focus(info.handle)

    time.sleep(1)

    if win32gui.GetForegroundWindow() != info.handle:
        raise RuntimeError(
            "Não foi possível garantir o foco do WinThor"
        )

    left, top, right, bottom = (
        win32gui.GetClientRect(info.handle)
    )

    left, top = win32gui.ClientToScreen(
        info.handle,
        (left, top),
    )

    right, bottom = win32gui.ClientToScreen(
        info.handle,
        (right, bottom),
    )

    screen_width, screen_height = pyautogui.size()

    left = max(0, left)
    top = max(0, top)
    right = min(screen_width, right)
    bottom = min(screen_height, bottom)

    region = (
        left,
        top,
        right - left,
        bottom - top,
    )

    if region[2] <= 0 or region[3] <= 0:
        raise RuntimeError("Área de captura inválida")

    logger.info(f"Região: {region}")

    path = vision.save_screenshot(
        "winthor_main.png",
        region=region,
    )

    logger.success(f"Imagem gerada: {path}")


if __name__ == "__main__":
    main()
