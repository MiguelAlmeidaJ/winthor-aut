
import time

import pyautogui
import win32gui
import win32process

from loguru import logger

from src.core.app_controller import AppController
from src.core.vision import VisionEngine
from src.core.input_controller import InputController
from src.core.credentials import CredentialStore


class CloudAuthentication:

    LOGIN_TITLE = "TOTVS Cloud - Linha Winthor"

    def __init__(self, dry_run=True):
        self.controller = AppController()
        self.vision = VisionEngine()
        self.dry_run = dry_run
        self.credentials = CredentialStore()

    def wait_for_login(self, timeout=60):
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            windows = [
                window
                for window in self.controller.get_windows()
                if window.title.casefold()
                == self.LOGIN_TITLE.casefold()
            ]

            if len(windows) > 1:
                raise RuntimeError(
                    "Múltiplas telas de login encontradas"
                )

            if len(windows) == 1:
                logger.success(
                    "Tela de autenticação identificada"
                )
                return windows[0]

            time.sleep(0.5)

        raise TimeoutError(
            "Tela de autenticação não localizada"
        )

    def get_region(self, handle):
        left, top, right, bottom = (
            win32gui.GetWindowRect(handle)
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
            raise RuntimeError(
                "Região da janela inválida"
            )

        return region

    def assert_point(self, window, x, y):
        if win32gui.GetForegroundWindow() != window.handle:
            raise RuntimeError(
                "Janela de autenticação perdeu o foco"
            )

        point_handle = win32gui.WindowFromPoint((x, y))

        root_handle = win32gui.GetAncestor(
            point_handle,
            2,
        )

        if root_handle != window.handle:
            raise RuntimeError(
                "Coordenada pertence a outra janela"
            )

        _, pid = win32process.GetWindowThreadProcessId(
            point_handle
        )

        if pid != window.pid:
            raise RuntimeError(
                "Coordenada pertence a outro processo"
            )

    def login(self):
        window = self.wait_for_login()

        self.controller.focus(window.handle)

        input_controller = InputController(
            vision=self.vision,
            target_handle=window.handle,
            dry_run=self.dry_run,
        )

        time.sleep(0.5)

        input_controller.assert_focus()

        region = self.get_region(window.handle)

        self.vision.wait_for(
            "authentication/environment.png",
            region=region,
            timeout=10,
            confidence=0.97,
        )

        logger.success(
            "Ambiente de conexão validado"
        )

        user_field = self.vision.wait_for(
            "authentication/field_user.png",
            region=region,
            timeout=10,
            confidence=0.95,
        )

        password_field = self.vision.wait_for(
            "authentication/field_password.png",
            region=region,
            timeout=10,
            confidence=0.95,
        )

        if user_field.y >= password_field.y:
            raise RuntimeError(
                "Posição dos campos de login inválida"
            )

        user_x = (
            user_field.x
            + int(user_field.width * 0.75)
        )

        user_y = user_field.center[1]

        password_x = (
            password_field.x
            + int(password_field.width * 0.75)
        )

        password_y = password_field.center[1]

        self.assert_point(
            window,
            user_x,
            user_y,
        )

        self.assert_point(
            window,
            password_x,
            password_y,
        )

        if self.dry_run:
            logger.info("[DRY-RUN] Limpar campo usuário")
            logger.info("[DRY-RUN] Preencher usuário")
            logger.info("[DRY-RUN] Limpar campo senha")
            logger.info("[DRY-RUN] Preencher senha")
            logger.info("[DRY-RUN] Pressionar Enter")
            logger.success("Simulação concluída")
            return

        credentials = self.credentials.get("cloud")

        for value in (
            credentials.username,
            credentials.password,
        ):
            if not value.isascii() or not value.isprintable():
                raise RuntimeError(
                    "Credencial requer entrada Unicode"
                )

        logger.info("Preenchendo usuário")

        self.assert_point(
            window,
            user_x,
            user_y,
        )

        input_controller.click_at(
            user_x,
            user_y,
        )

        input_controller.clear_field()

        time.sleep(0.2)

        input_controller.write(
            credentials.username
        )

        logger.info("Preenchendo senha")

        self.assert_point(
            window,
            password_x,
            password_y,
        )

        input_controller.click_at(
            password_x,
            password_y,
        )

        input_controller.clear_field()

        time.sleep(0.2)

        input_controller.write(
            credentials.password
        )

        del credentials

        input_controller.assert_focus()

        if self.get_region(window.handle) != region:
            raise RuntimeError(
                "A janela de autenticação mudou de posição"
            )

        self.vision.wait_for(
            "authentication/environment.png",
            region=region,
            timeout=10,
            confidence=0.97,
        )

        input_controller.assert_focus()

        logger.info(
            "Solicitando autenticação através do Enter"
        )

        input_controller.press("enter")

        portal = self.wait_for_portal(
            pid=window.pid,
            timeout=60,
        )

        logger.success(
            "Autenticação na TOTVS Cloud concluída"
        )

        return portal

    def wait_for_portal(self, pid, timeout=60):
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            for window in self.controller.get_windows():

                if window.pid != pid:
                    continue

                if not window.title.casefold().startswith(
                    "totvs cloud - linha winthor -"
                ):
                    continue

                return window

            time.sleep(0.5)

        raise TimeoutError(
            "Portal não identificado após autenticação. "
            "Verifique a tela antes de tentar novamente."
        )
