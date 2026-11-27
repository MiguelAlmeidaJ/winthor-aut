
import pyautogui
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

        self.assert_focus()

        left, top, right, bottom = (
            win32gui.GetWindowRect(self.target_handle)
        )

        if not (left <= x < right and top <= y < bottom):
            raise RuntimeError(
                "Elemento localizado fora da janela alvo"
            )

        if self.dry_run:
            logger.info(
                f"[DRY-RUN] Clique em {template_name}: "
                f"({x}, {y})"
            )
            return match

        pyautogui.click(
            x,
            y,
            clicks=clicks,
            interval=0.15,
        )

        return match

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
        self.assert_focus()

        left, top, right, bottom = (
            win32gui.GetWindowRect(self.target_handle)
        )

        if not (left <= x < right and top <= y < bottom):
            raise RuntimeError(
                "Coordenada fora da janela alvo"
            )

        if self.dry_run:
            logger.info(
                f"[DRY-RUN] Clique em ({x}, {y})"
            )
            return

        pyautogui.click(
            x,
            y,
            clicks=clicks,
            interval=0.15,
        )