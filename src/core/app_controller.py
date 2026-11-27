
import re
import os
import subprocess
import time

from pathlib import Path
from dataclasses import dataclass

import psutil
from dotenv import load_dotenv
from loguru import logger
from pywinauto import Desktop

load_dotenv()


@dataclass
class WindowInfo:
    handle: int
    pid: int
    title: str
    window_class: str


class AppController:

    def __init__(self):
        self.executable = Path(
            os.getenv(
                "APP_CONTROLLER_PATH",
                "C:/Program Files (x86)/GraphOn/"
                "AppController/AppController.exe",
            )
        )

        self.process_name = os.getenv(
            "APP_CONTROLLER_PROCESS",
            "AppController.exe",
        )

        self.window_class = os.getenv(
            "APP_CONTROLLER_WINDOW_CLASS",
            "DisplayClientWindowClass",
        )

        self.desktop = Desktop(backend="win32")

    @staticmethod
    def normalize_title(title: str) -> str:
        """Corrige a codificação dos títulos remotos."""

        if not title:
            return ""

        pattern = (
            r"^(TOTVS|WinThor|PC Sistemas|"
            r"Janela do Programa|\d{1,6}\s*-)"
        )

        if re.match(
            pattern,
            title,
            flags=re.IGNORECASE,
        ):
            return title.strip()

        try:
            decoded = (
                title.encode(
                    "utf-16-le",
                    errors="ignore",
                )
                .split(b"\x00", 1)[0]
                .decode(
                    "cp1252",
                    errors="replace",
                )
                .strip()
            )

            if re.match(
                pattern,
                decoded,
                flags=re.IGNORECASE,
            ):
                return decoded

        except (UnicodeError, ValueError):
            pass

        return title.strip()

    def get_processes(self) -> list[psutil.Process]:
        processes = []

        for process in psutil.process_iter(["name"]):
            try:
                name = process.info["name"] or ""

                if name.lower() == self.process_name.lower():
                    processes.append(process)

            except (
                psutil.NoSuchProcess,
                psutil.AccessDenied,
            ):
                continue

        return processes

    def is_running(self) -> bool:
        return bool(self.get_processes())

    def get_windows(
        self,
        include_embedded: bool = False,
    ) -> list[WindowInfo]:
        windows = []

        pids = {
            process.pid
            for process in self.get_processes()
        }

        if not pids:
            return windows

        for window in self.desktop.windows():
            try:
                pid = window.process_id()

                if pid not in pids:
                    continue

                if window.class_name() != self.window_class:
                    continue

                if not window.is_visible():
                    continue

                rect = window.rectangle()

                if rect.width() <= 0 or rect.height() <= 0:

                    if not include_embedded:
                        continue

                title = self.normalize_title(
                    window.window_text()
                )

                if not title:
                    continue

                windows.append(
                    WindowInfo(
                        handle=window.handle,
                        pid=pid,
                        title=title,
                        window_class=window.class_name(),
                    )
                )

            except Exception as error:
                logger.debug(
                    f"Janela indisponível: {error}"
                )

        return windows

    def get_portal_window(self) -> WindowInfo:
        return self.wait_for_window(
            title_contains="TOTVS Cloud",
            timeout=30,
        )

    def get_winthor_window(self) -> WindowInfo:
        return self.wait_for_window(
            title_contains="WinThor - versão",
            timeout=30,
        )

    def start(self):
        if self.is_running():
            logger.info(
                "App Controller já está em execução"
            )
            return

        if not self.executable.is_file():
            raise FileNotFoundError(
                f"Executável não encontrado: "
                f"{self.executable}"
            )

        logger.info("Iniciando App Controller")

        subprocess.Popen(
            [str(self.executable)],
            cwd=str(self.executable.parent),
        )

    def wait_for_window(
        self,
        title_contains: str,
        timeout: int = 60,
    ) -> WindowInfo:

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            for window in self.get_windows():

                if title_contains.lower() in window.title.lower():

                    logger.success(
                        f"Janela encontrada: {window.title}"
                    )

                    return window

            time.sleep(1)

        raise TimeoutError(
            f"Janela não encontrada: {title_contains}"
        )

    def focus(self, handle: int):
        valid_handles = {
            window.handle
            for window in self.get_windows()
        }

        if handle not in valid_handles:
            raise RuntimeError(
                "Janela inválida ou não pertence "
                "ao App Controller"
            )

        window = self.desktop.window(
            handle=handle
        )

        if window.is_minimized():
            window.restore()

        window.set_focus()

        logger.info(
            f"Janela selecionada: {handle}"
        )

        return window
