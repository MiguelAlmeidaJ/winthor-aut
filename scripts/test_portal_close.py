
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import argparse
import time

import psutil
import win32gui
import win32con
import win32process

from loguru import logger

from src.core.portal import PortalClient


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--execute",
        action="store_true",
    )

    args = parser.parse_args()

    client = PortalClient(
        dry_run=not args.execute
    )

    client.attach()

    handle = client.window.handle
    pid = client.window.pid

    process = psutil.Process(pid)

    other_windows = [
        window
        for window in client.controller.get_windows()
        if window.pid == pid
        and window.handle != handle
    ]

    if other_windows:
        raise RuntimeError(
            "Existem outras janelas abertas na sessão"
        )

    logger.info(f"Handle do portal: {handle}")
    logger.info(f"PID: {pid}")

    if not args.execute:
        logger.info(
            "[DRY-RUN] Enviar WM_CLOSE ao portal"
        )
        return

    client.input.assert_focus()

    _, current_pid = (
        win32process.GetWindowThreadProcessId(handle)
    )

    if current_pid != pid:
        raise RuntimeError("Processo da janela divergente")

    logger.info("Enviando comando WM_CLOSE")

    win32gui.PostMessage(
        handle,
        win32con.WM_CLOSE,
        0,
        0,
    )

    deadline = time.monotonic() + 20
    detected = set()

    while time.monotonic() < deadline:

        if not process.is_running():
            logger.success(
                "App Controller encerrado"
            )
            return

        if not win32gui.IsWindow(handle):
            if "closed" not in detected:
                logger.success("Janela do portal encerrada")
                detected.add("closed")

        foreground = win32gui.GetForegroundWindow()

        if foreground:
            _, foreground_pid = (
                win32process.GetWindowThreadProcessId(
                    foreground
                )
            )

            if foreground_pid == pid:

                title = (
                    client.controller.normalize_title(
                        win32gui.GetWindowText(foreground)
                    )
                )

                identity = (foreground, title)

                if identity not in detected:
                    detected.add(identity)

                    logger.info(
                        f"Janela ativa: {title} | "
                        f"Handle: {foreground}"
                    )

        time.sleep(0.5)

    if win32gui.IsWindow(handle):
        logger.warning("Portal permanece aberto")
    else:
        logger.warning(
            "Portal fechado, mas processo permanece ativo"
        )

    raise SystemExit(1)


if __name__ == "__main__":
    main()
