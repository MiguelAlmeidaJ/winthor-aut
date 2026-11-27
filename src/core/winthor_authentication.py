
import time

import win32gui
import win32process

from loguru import logger

from src.core.app_controller import AppController
from src.core.authentication import CloudAuthentication
from src.core.credentials import CredentialStore
from src.core.vision import VisionEngine
from src.core.input_controller import InputController
from src.core.winthor import WinThorClient


class WinThorAuthentication:

    TEMPLATE_DIR = "winthor_login"
    LOGIN_TITLE = "PC Sistemas - Controle de Acesso"

    def __init__(self, dry_run=True):
        self.controller = AppController()
        self.vision = VisionEngine()
        self.credentials = CredentialStore()
        self.cloud = CloudAuthentication()

        self.dry_run = dry_run
        self.window = None
        self.input = None

    def attach(self, timeout=60):
        logger.info(
            "Aguardando autenticação interna do WinThor"
        )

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
                    "Múltiplas janelas de autenticação"
                )

            if not windows:
                time.sleep(0.5)
                continue

            candidate = windows[0]

            self.controller.focus(candidate.handle)

            time.sleep(0.5)

            if (
                win32gui.GetForegroundWindow()
                != candidate.handle
            ):
                raise RuntimeError(
                    "Não foi possível garantir o foco "
                    "da janela de autenticação"
                )

            region = self.cloud.get_region(
                candidate.handle
            )

            match = self.vision.find(
                f"{self.TEMPLATE_DIR}/login_screen.png",
                region=region,
                confidence=0.95,
            )

            if match is None:
                time.sleep(0.5)
                continue

            point_handle = win32gui.WindowFromPoint(
                match.center
            )

            root_handle = win32gui.GetAncestor(
                point_handle,
                2,
            )

            if root_handle != candidate.handle:
                raise RuntimeError(
                    "Formulário pertence a outra janela"
                )

            self.window = candidate

            self.input = InputController(
                vision=self.vision,
                target_handle=candidate.handle,
                dry_run=self.dry_run,
            )

            self.input.assert_focus()

            logger.success(
                "Janela de autenticação identificada"
            )

            logger.info(
                f"Título: {self.window.title}"
            )

            logger.info(
                f"Handle: {self.window.handle}"
            )

            logger.info(
                f"PID: {self.window.pid}"
            )

            logger.info(
                f"Região: {region}"
            )

            return self

        raise TimeoutError(
            "Janela PC Sistemas - Controle de Acesso "
            "não localizada ou não validada"
        )

    def get_region(self):
        if self.window is None:
            raise RuntimeError(
                "Tela de autenticação não localizada"
            )

        self.input.assert_focus()

        return self.cloud.get_region(
            self.window.handle
        )

    def find_element(
        self,
        name,
        region,
        confidence=0.95,
        timeout=15,
    ):
        self.input.assert_focus()

        match = self.vision.wait_for(
            f"{self.TEMPLATE_DIR}/{name}.png",
            region=region,
            confidence=confidence,
            timeout=timeout,
        )

        self.input.assert_focus()

        self.assert_point(*match.center)

        return match

    def assert_point(self, x, y):
        self.input.assert_focus()

        point_handle = win32gui.WindowFromPoint(
            (x, y)
        )

        root_handle = win32gui.GetAncestor(
            point_handle,
            2,
        )

        if root_handle != self.window.handle:
            raise RuntimeError(
                "Coordenada pertence a outra janela"
            )

        _, pid = win32process.GetWindowThreadProcessId(
            point_handle
        )

        if pid != self.window.pid:
            raise RuntimeError(
                "Coordenada pertence a outro processo"
            )

    def assert_region(self, region):
        self.input.assert_focus()

        if self.get_region() != region:
            raise RuntimeError(
                "A janela mudou de posição"
            )

    def validate_environment(self, region):
        self.assert_region(region)

        store = self.find_element(
            "expected_store",
            region,
            confidence=0.99,
        )

        company = self.find_element(
            "expected_company",
            region,
            confidence=0.99,
        )

        if store.y >= company.y:
            raise RuntimeError(
                "Posição da loja e empresa inválida"
            )

        logger.success(
            "Referências de loja e empresa validadas"
        )

        return store, company

    def login(self):
        if self.window is None:
            self.attach()

        region = self.get_region()

        screen = self.find_element(
            "login_screen",
            region,
            timeout=30,
        )

        user = self.find_element(
            "label_user",
            region,
        )

        password = self.find_element(
            "label_password",
            region,
        )

        store, company = self.validate_environment(
            region
        )

        button = self.find_element(
            "btn_enter",
            region,
            confidence=0.97,
        )

        if not (
            screen.center[1]
            < user.center[1]
            < password.center[1]
            < store.center[1]
            < company.center[1]
            < button.center[1]
        ):
            raise RuntimeError(
                "Disposição dos elementos inválida"
            )

        field_x = button.center[0]

        user_x = field_x
        user_y = user.center[1]

        password_x = field_x
        password_y = password.center[1]

        if not (
            user.x + user.width < user_x
            and password.x + password.width < password_x
        ):
            raise RuntimeError(
                "Posição dos campos inválida"
            )

        self.assert_point(user_x, user_y)
        self.assert_point(password_x, password_y)
        self.assert_point(*button.center)

        logger.debug(
            f"Campo usuário: ({user_x}, {user_y})"
        )

        logger.debug(
            f"Campo senha: ({password_x}, {password_y})"
        )

        logger.debug(
            f"Botão Entrar: {button.center}"
        )

        if self.dry_run:
            logger.info("[DRY-RUN] Preencher usuário")
            logger.info("[DRY-RUN] Preencher senha")
            logger.info("[DRY-RUN] Clicar em Entrar")

            logger.success("Simulação concluída")
            return

        credentials = self.credentials.get("winthor")

        if not all(
            value.isascii() and value.isprintable()
            for value in (
                credentials.username,
                credentials.password,
            )
        ):
            raise RuntimeError(
                "Credencial requer entrada Unicode"
            )

        logger.info("Preenchendo usuário do ERP")

        self.assert_region(region)
        self.assert_point(user_x, user_y)

        self.input.click_at(user_x, user_y)
        self.input.clear_field()
        time.sleep(0.2)
        self.input.write(credentials.username)

        time.sleep(0.5)

        self.validate_environment(region)

        logger.info("Preenchendo senha do ERP")

        self.assert_region(region)
        self.assert_point(password_x, password_y)

        self.input.click_at(
            password_x,
            password_y,
        )

        self.input.clear_field()
        time.sleep(0.2)
        self.input.write(credentials.password)

        del credentials

        self.validate_environment(region)

        self.assert_region(region)
        self.assert_point(*button.center)

        logger.info(
            "Solicitando autenticação no ERP"
        )

        self.input.click_at(*button.center)

        return self.wait_for_main_screen()

    def wait_for_main_screen(self, timeout=90):
        deadline = time.monotonic() + timeout

        logger.info(
            "Aguardando tela principal do WinThor"
        )

        while time.monotonic() < deadline:

            windows = [
                window
                for window in self.controller.get_windows()
                if window.title.casefold().startswith(
                    "winthor - versão"
                )
            ]

            if len(windows) > 1:
                raise RuntimeError(
                    "Múltiplas sessões do WinThor"
                )

            if len(windows) == 1:

                window = windows[0]

                if window.pid != self.window.pid:
                    raise RuntimeError(
                        "WinThor pertence a outra conexão"
                    )

                client = WinThorClient(
                    dry_run=self.dry_run
                )

                client.attach()

                if (
                    client.window.handle != window.handle
                    or client.window.pid != window.pid
                ):
                    raise RuntimeError(
                        "Sessão do WinThor divergente"
                    )

                logger.success(
                    "Autenticação interna concluída"
                )

                return client

            time.sleep(0.5)

        raise TimeoutError(
            "Tela principal não identificada. "
            "Verifique se existe alguma mensagem pendente."
        )
