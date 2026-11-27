
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import win32gui
import win32process
import psutil
import mss
import mss.tools

from pathlib import Path
from loguru import logger


def decode_title(title):

    if not title:
        return title

    # Preserva títulos que já estão corretos.
    if title.startswith((
        "TOTVS",
        "WinThor",
        "PC Sistemas",
        "Janela do Programa",
    )):
        return title

    if title[:3].isdigit():
        return title

    try:

        decoded = (
            title.encode("utf-16-le")
            .split(b"\x00", 1)[0]
            .decode("cp1252")
        )

        if len(decoded) < 3:
            return title

        if not all(
            char.isprintable()
            for char in decoded
        ):
            return title

        return decoded

    except (UnicodeError, ValueError):
        return title


def main():

    foreground = win32gui.GetForegroundWindow()

    directory = Path(
        "storage/screenshots/diagnostics"
    )

    directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    windows = []

    def callback(handle, _):

        if not win32gui.IsWindowVisible(handle):
            return True

        _, pid = (
            win32process.GetWindowThreadProcessId(
                handle
            )
        )

        try:
            process = psutil.Process(pid).name()

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
        ):
            return True

        if "appcontroller" not in process.lower():
            return True

        windows.append(handle)

        title = win32gui.GetWindowText(handle)
        decoded = decode_title(title)

        left, top, right, bottom = (
            win32gui.GetWindowRect(handle)
        )

        logger.info("=" * 60)
        logger.info(f"Handle: {handle}")
        logger.info(f"PID: {pid}")
        logger.info(f"Processo: {process}")
        logger.info(f"Título original: {title!r}")
        logger.info(f"Título decodificado: {decoded!r}")

        logger.info(
            f"Classe: {win32gui.GetClassName(handle)}"
        )

        logger.info(
            f"Primeiro plano: {handle == foreground}"
        )

        logger.info(
            f"Região: "
            f"({left}, {top}, "
            f"{right-left}, {bottom-top})"
        )

        return True

    win32gui.EnumWindows(callback, None)

    logger.info(
        f"Total de janelas AppController: {len(windows)}"
    )

    with mss.MSS() as sct:

        for index, monitor in enumerate(
            sct.monitors[1:],
            start=1,
        ):

            screenshot = sct.grab(monitor)

            filename = directory / (
                f"monitor_{index}.png"
            )

            mss.tools.to_png(
                screenshot.rgb,
                screenshot.size,
                output=str(filename),
            )

            logger.success(
                f"Captura salva: {filename}"
            )

    logger.success(
        "Diagnóstico concluído. "
        "Nenhuma interação realizada."
    )


if __name__ == "__main__":
    main()
