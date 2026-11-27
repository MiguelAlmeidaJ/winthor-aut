
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import argparse
import time

import win32gui
import win32process

from loguru import logger
from pywinauto import Desktop

from src.core.winthor import WinThorClient


def main():
    parser = argparse.ArgumentParser(
        description="Diagnóstico de encerramento do WinThor"
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Permitir encerramento real do WinThor",
    )

    args = parser.parse_args()

    client = WinThorClient(
        dry_run=not args.execute
    )

    client.attach()

    pid = client.window.pid
    handle = client.window.handle

    logger.info(f"Janela principal: {handle}")
    logger.info(f"PID: {pid}")

    windows = client.controller.get_windows()

    routines = [
        window
        for window in windows
        if window.pid == pid
        and window.title.split(" - ", 1)[0].isdigit()
    ]

    if routines:
        raise RuntimeError(
            "Existem rotinas abertas. "
            "Encerre-as antes de continuar."
        )

    logger.info("Solicitando encerramento do WinThor")

    client.input.hotkey("alt", "f4")

    if not args.execute:
        logger.success("Simulação concluída")
        return

    desktop = Desktop(backend="win32")

    deadline = time.monotonic() + 20
    detected = set()

    while time.monotonic() < deadline:

        foreground = win32gui.GetForegroundWindow()

        for window in desktop.windows():

            try:
                if window.process_id() != pid:
                    continue

                if not window.is_visible():
                    continue

                rect = window.rectangle()

                if rect.width() <= 0 or rect.height() <= 0:
                    continue

                title = (
                    client.controller.normalize_title(
                        window.window_text()
                    )
                )

                identity = (
                    window.handle,
                    title,
                    foreground == window.handle,
                )

                if identity in detected:
                    continue

                detected.add(identity)

                print("\n" + "=" * 60)
                print(f"Handle: {window.handle}")
                print(f"Título: {title}")
                print(f"Classe: {window.class_name()}")
                print(
                    f"Dimensões: "
                    f"{rect.width()}x{rect.height()}"
                )
                print(
                    f"Primeiro plano: "
                    f"{foreground == window.handle}"
                )

            except Exception as error:
                logger.debug(
                    f"Janela indisponível: {error}"
                )

        if not win32gui.IsWindow(handle):
            logger.success(
                "Janela principal do WinThor encerrada"
            )
            return

        time.sleep(0.5)

    logger.warning(
        "WinThor ainda está aberto. "
        "Verifique se existe uma confirmação pendente."
    )


if __name__ == "__main__":
    main()
