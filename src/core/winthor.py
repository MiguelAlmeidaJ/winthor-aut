
import re
import time

import pyautogui
import win32gui

from loguru import logger

from src.core.app_controller import AppController
from src.core.vision import VisionEngine
from src.core.input_controller import InputController


class WinThorClient:

    def __init__(self, dry_run=True):
        self.controller = AppController()
        self.vision = VisionEngine()
        self.dry_run = dry_run

        self.window = None
        self.input = None

    def attach(self):
        logger.info("Conectando à sessão do WinThor")

        self.window = self.controller.get_winthor_window()

        self.controller.focus(self.window.handle)

        self.input = InputController(
            vision=self.vision,
            target_handle=self.window.handle,
            dry_run=self.dry_run,
        )

        time.sleep(1)

        self.input.assert_focus()
        self.ensure_main_screen()

        logger.success("Sessão do WinThor localizada")

        return self

    def get_region(self):
        if self.window is None:
            raise RuntimeError("WinThor ainda não conectado")

        handle = self.window.handle

        left, top, right, bottom = (
            win32gui.GetClientRect(handle)
        )

        left, top = win32gui.ClientToScreen(
            handle, (left, top)
        )

        right, bottom = win32gui.ClientToScreen(
            handle, (right, bottom)
        )

        screen_width, screen_height = pyautogui.size()

        left = max(0, left)
        top = max(0, top)
        right = min(screen_width, right)
        bottom = min(screen_height, bottom)

        width = right - left
        height = bottom - top

        if width <= 0 or height <= 0:
            raise RuntimeError("Região da janela inválida")

        return left, top, width, height

    def ensure_main_screen(self):
        self.input.assert_focus()

        region = self.get_region()

        templates = (
            "winthor/main_screen.png",
            "winthor/label_routine.png",
            "winthor/btn_open_routine.png",
        )

        for template in templates:
            self.vision.wait_for(
                template,
                region=region,
                timeout=15,
            )

    def open_routine(self, routine_code):
        code = str(routine_code).strip()

        if not code.isascii() or not code.isdigit():
            raise ValueError("Código de rotina inválido")

        self.ensure_main_screen()

        region = self.get_region()

        label = self.vision.wait_for(
            "winthor/label_routine.png",
            region=region,
            timeout=10,
        )

        button = self.vision.wait_for(
            "winthor/btn_open_routine.png",
            region=region,
            timeout=10,
        )

        label_right = label.x + label.width
        button_left = button.x

        gap = button_left - label_right

        if not 15 <= gap <= 200:
            raise RuntimeError(
                "Posição do campo Rotina inválida"
            )

        if abs(label.center[1] - button.center[1]) > 15:
            raise RuntimeError("Elementos desalinhados")

        field_x = label_right + gap // 2
        field_y = button.center[1]

        logger.info(f"Abrindo rotina: {code}")

        self.input.click_at(field_x, field_y)
        self.input.hotkey("ctrl", "a")
        self.input.write(code)

        time.sleep(0.5)

        self.input.press("enter")

        if self.dry_run:
            logger.success(
                "[DRY-RUN] Sequência simulada"
            )
            return

        logger.info(
            f"Solicitação de abertura da rotina {code} enviada"
        )

    def wait_for_routine_window(
        self,
        previous_handles: set[int],
        routine_code: str,
        timeout: int = 30,
    ):
        deadline = time.monotonic() + timeout

        code = str(routine_code)
        detected_handles = set()

        while time.monotonic() < deadline:

            windows = self.controller.get_windows()

            for window in windows:

                if window.handle in previous_handles:
                    continue

                if window.pid != self.window.pid:
                    continue

                if not window.title:
                    continue

                if window.handle not in detected_handles:
                    logger.info(
                        f"Nova janela detectada: {window.title}"
                    )

                    detected_handles.add(window.handle)

                if not re.match(
                    rf"^{re.escape(code)}\s*-",
                    window.title,
                ):
                    continue

                logger.success(
                    f"Janela da rotina {code} identificada"
                )

                return window

            time.sleep(0.5)

        raise TimeoutError(
            f"Não foi possível identificar a janela "
            f"da rotina {code} em {timeout}s"
        )

    def close_routine(self, routine, timeout=30):

        if self.window is None:
            raise RuntimeError("WinThor não conectado")

        if routine.handle == self.window.handle:
            raise RuntimeError(
                "Não é permitido fechar a janela principal"
            )

        if routine.pid != self.window.pid:
            raise RuntimeError(
                "A rotina pertence a outra sessão"
            )

        if not re.match(r"^\d+\s*-", routine.title):
            raise RuntimeError(
                "A janela não possui título de rotina válido"
            )

        current = next(
            (
                window
                for window in self.controller.get_windows()
                if window.handle == routine.handle
                and window.pid == routine.pid
                and window.title == routine.title
            ),
            None,
        )

        if current is None:
            raise RuntimeError(
                "Janela da rotina não está disponível"
            )

        logger.info(
            f"Encerrando rotina: {routine.title}"
        )

        if self.dry_run:
            logger.info(
                "[DRY-RUN] Encerrar rotina"
            )
            return

        self.controller.focus(routine.handle)

        routine_input = InputController(
            vision=self.vision,
            target_handle=routine.handle,
            dry_run=False,
        )

        routine_input.assert_focus()
        routine_input.hotkey("alt", "f4")

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            if not win32gui.IsWindow(routine.handle):

                logger.info(
                    "Janela da rotina encerrada"
                )

                self.controller.focus(
                    self.window.handle
                )

                time.sleep(0.5)

                self.ensure_main_screen()

                logger.success(
                    "Rotina encerrada e tela principal validada"
                )

                return

            time.sleep(0.5)

        raise TimeoutError(
            "A rotina não foi encerrada. "
            "Verifique se existe uma confirmação pendente."
        )
