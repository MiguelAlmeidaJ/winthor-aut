import mss
import mss.tools

import argparse
import ctypes
import time

from datetime import datetime
from pathlib import Path

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import pyautogui
import win32gui
import win32process

from loguru import logger

from src.core.session import SessionManager
from src.core.instance_lock import InstanceLock


ALLOWED_ROUTINES = {
    "552",
    "507",
    "506",
    "335",
}


def capture_window(window, routine_code):

    handle = window.handle

    if not win32gui.IsWindow(handle):
        raise RuntimeError(
            "Handle da rotina inválido"
        )

    if win32gui.GetForegroundWindow() != handle:
        raise RuntimeError(
            "Rotina não está em primeiro plano"
        )

    _, pid = win32process.GetWindowThreadProcessId(
        handle
    )

    if pid != window.pid:
        raise RuntimeError(
            "Processo proprietário divergente"
        )

    left, top, right, bottom = (
        win32gui.GetWindowRect(handle)
    )

    width = right - left
    height = bottom - top

    if width <= 0 or height <= 0:
        raise RuntimeError(
            "Dimensões inválidas da janela"
        )

    directory = (
        Path("storage")
        / "screenshots"
        / "routines"
        / routine_code
    )

    directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    filename = directory / (
        f"routine_{routine_code}_{timestamp}.png"
    )

    with mss.MSS() as sct:

        virtual_screen = sct.monitors[0]

        logger.info(
            f"Área de trabalho virtual: "
            f"{virtual_screen}"
        )

        for index, monitor in enumerate(
            sct.monitors[1:],
            start=1,
        ):
            logger.info(
                f"Monitor {index}: {monitor}"
            )

        virtual_left = virtual_screen["left"]
        virtual_top = virtual_screen["top"]

        virtual_right = (
            virtual_left
            + virtual_screen["width"]
        )

        virtual_bottom = (
            virtual_top
            + virtual_screen["height"]
        )

        if not (
            left >= virtual_left
            and top >= virtual_top
            and right <= virtual_right
            and bottom <= virtual_bottom
        ):
            raise RuntimeError(
                "Janela parcialmente fora da "
                "área de trabalho virtual"
            )

        region = {
            "left": left,
            "top": top,
            "width": width,
            "height": height,
        }

        # Revalida a janela imediatamente
        # antes da captura.

        if win32gui.GetForegroundWindow() != handle:
            raise RuntimeError(
                "Foco perdido antes da captura"
            )

        if win32gui.GetWindowRect(handle) != (
            left, top, right, bottom
        ):
            raise RuntimeError(
                "Janela mudou de posição"
            )

        screenshot = sct.grab(region)

        if (
            win32gui.GetForegroundWindow() != handle
            or win32gui.GetWindowRect(handle) != (
                left, top, right, bottom
            )
        ):
            raise RuntimeError(
                "Janela alterada durante a captura"
            )

        mss.tools.to_png(
            screenshot.rgb,
            screenshot.size,
            output=str(filename),
        )

    logger.info(
        f"Rotina: {routine_code}"
    )

    logger.info(
        f"Título: {window.title}"
    )

    logger.info(
        f"Handle: {handle} | PID: {pid}"
    )

    logger.info(
        f"Região: ({left}, {top}, {width}, {height})"
    )

    logger.info(
        f"Resolução: {width}x{height}"
    )

    logger.success(
        f"Captura salva: {filename}"
    )


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Inspeção visual de rotinas WinThor"
        )
    )

    parser.add_argument(
        "--routine",
        required=True,
        choices=sorted(ALLOWED_ROUTINES),
    )

    parser.add_argument(
        "--execute",
        action="store_true",
    )

    args = parser.parse_args()

    routine_code = args.routine

    if not args.execute:

        logger.info(
            "[DRY-RUN] Inspeção visual"
        )

        logger.info(
            f"Rotina selecionada: {routine_code}"
        )

        logger.info(
            "Nenhuma interação será realizada"
        )

        return

    logger.warning(
        "Modo de inspeção visual real. "
        "Nenhum processamento será confirmado."
    )

    with InstanceLock():

        session = SessionManager()

        try:

            session.connect()

            window = session.open_routine(
                routine_code
            )

            if window is None:
                raise RuntimeError(
                    "Janela da rotina não identificada"
                )

            session.winthor.controller.focus(
                window.handle
            )

            time.sleep(1)

            capture_window(
                window,
                routine_code,
            )

            session.close_routine()

            session.disconnect()

            logger.success(
                "Inspeção concluída com sucesso"
            )

        except Exception as error:

            logger.error(
                f"Falha na inspeção: "
                f"{type(error).__name__}"
            )

            logger.warning(
                "Verifique manualmente o estado "
                "do WinThor antes de repetir."
            )

            raise


if __name__ == "__main__":
    main()
