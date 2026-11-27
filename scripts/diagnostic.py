import platform
import sys

import cv2
import pyautogui
from pywinauto import Desktop
from loguru import logger


def main():
    logger.info("Iniciando diagnóstico do WinThor Worker")

    print("\n=== AMBIENTE ===")
    print(f"Python: {sys.version}")
    print(f"Sistema: {platform.platform()}")
    print(f"OpenCV: {cv2.__version__}")

    width, height = pyautogui.size()

    print(f"Resolução: {width}x{height}")

    for backend in ("win32", "uia"):
        print(f"\n=== BACKEND: {backend.upper()} ===")

        try:
            windows = Desktop(backend=backend).windows()

            for window in windows:
                try:
                    title = window.window_text()

                    if title and window.is_visible():
                        print(
                            f"PID: {window.process_id()} | "
                            f"Handle: {window.handle} | "
                            f"Classe: {window.class_name()} | "
                            f"Título: {title}"
                        )

                except Exception:
                    continue

        except Exception as error:
            logger.error(f"Erro no backend {backend}: {error}")

    logger.success("Diagnóstico finalizado")


if __name__ == "__main__":
    main()