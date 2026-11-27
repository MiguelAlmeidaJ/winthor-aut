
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

    windows = [
        window
        for window in controller.get_windows()
        if window.title.casefold()
        == "TOTVS Cloud - Linha Winthor".casefold()
    ]

    if len(windows) != 1:
        raise RuntimeError(
            "Tela de autenticação não identificada "
            "de forma inequívoca"
        )

    window = windows[0]

    controller.focus(window.handle)

    time.sleep(1)

    if win32gui.GetForegroundWindow() != window.handle:
        raise RuntimeError("Janela perdeu o foco")

    left, top, right, bottom = (
        win32gui.GetWindowRect(window.handle)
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
        raise RuntimeError("Região inválida")

    vision.save_screenshot(
        "cloud_login.png",
        region=region,
    )

    logger.success("Captura de autenticação concluída")


if __name__ == "__main__":
    main()
