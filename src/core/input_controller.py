import pyautogui

import win32process
import win32api
import win32con
import win32gui

from loguru import logger

from src.core.vision import VisionEngine


class InputController:

    def __init__(
        self,
        vision: VisionEngine,
        target_handle: int,
        dry_run=True,
    ):
        self.vision = vision
        self.target_handle = target_handle
        self.dry_run = dry_run

        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.25

    def assert_point_owner(self, x, y):

        self.assert_focus()

        if not win32gui.IsWindow(self.target_handle):
            raise RuntimeError("Janela alvo inválida")

        left, top, right, bottom = (
            win32gui.GetWindowRect(
                self.target_handle
            )
        )

        if not (left <= x < right and top <= y < bottom):
            raise RuntimeError(
                "Coordenada fora da janela alvo"
            )

        point_handle = win32gui.WindowFromPoint(
            (x, y)
        )

        if not point_handle:
            raise RuntimeError(
                "Nenhuma janela encontrada na coordenada"
            )

        root_handle = win32gui.GetAncestor(
            point_handle,
            2,
        )

        if root_handle != self.target_handle:
            raise RuntimeError(
                "Coordenada pertence a outra janela"
            )

        _, target_pid = (
            win32process.GetWindowThreadProcessId(
                self.target_handle
            )
        )

        _, point_pid = (
            win32process.GetWindowThreadProcessId(
                point_handle
            )
        )

        if target_pid != point_pid:
            raise RuntimeError(
                "Processo proprietário divergente"
            )

        self.assert_focus()

    def assert_focus(self):
        foreground = win32gui.GetForegroundWindow()

        if foreground != self.target_handle:
            raise RuntimeError(
                "A janela alvo perdeu o foco. "
                "Operação interrompida."
            )

    def click_image(
        self,
        template_name,
        timeout=30,
        clicks=1,
        region=None,
    ):

        self.assert_focus()

        match = self.vision.wait_for(
            template_name,
            timeout=timeout,
            region=region,
        )

        x, y = match.center

        self.click_at(
            x,
            y,
            clicks=clicks,
        )

        return match

    def clear_field(self):
        self.assert_focus()

        if self.dry_run:
            logger.info("[DRY-RUN] Limpar campo")
            return

        pyautogui.press("end")

        self.assert_focus()

        pyautogui.keyDown("shift")

        try:
            pyautogui.press("home")
        finally:
            pyautogui.keyUp("shift")

        self.assert_focus()

        pyautogui.press("backspace")

        # Proteção adicional caso a seleção
        # não seja interpretada corretamente.
        pyautogui.press(
            "delete",
            presses=100,
            interval=0.01,
        )

        pyautogui.press("home")

        pyautogui.press(
            "backspace",
            presses=100,
            interval=0.01,
        )

        logger.debug("Comandos de limpeza enviados")

    def write(self, text, interval=0.05):
        self.assert_focus()

        if self.dry_run:
            logger.info("[DRY-RUN] Entrada de texto")
            return

        pyautogui.write(
            str(text),
            interval=interval,
        )

    def press(self, key):
        self.assert_focus()

        if self.dry_run:
            logger.info(f"[DRY-RUN] Tecla: {key}")
            return

        pyautogui.press(key)

    def hotkey(self, *keys):
        self.assert_focus()

        if self.dry_run:
            logger.info("[DRY-RUN] Atalho de teclado")
            return

        pyautogui.hotkey(*keys)

    def click_at(self, x, y, clicks=1):

        x = int(x)
        y = int(y)

        if clicks not in (1, 2):
            raise ValueError(
                "Quantidade de cliques inválida"
            )

        self.assert_point_owner(x, y)

        if self.dry_run:

            logger.info(
                f"[DRY-RUN] Clique em ({x}, {y})"
            )

            return

        pyautogui.failSafeCheck()

        win32api.SetCursorPos((x, y))

        if win32api.GetCursorPos() != (x, y):
            raise RuntimeError(
                "Cursor não alcançou a coordenada"
            )

        self.assert_point_owner(x, y)

        pyautogui.failSafeCheck()

        pyautogui.click(
            clicks=clicks,
            interval=0.15,
        )