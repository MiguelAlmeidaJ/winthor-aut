
import time
from enum import Enum

import win32gui

from loguru import logger

from src.core.app_controller import AppController
from src.core.authentication import CloudAuthentication
from src.core.portal import PortalClient
from src.core.winthor_authentication import (
    WinThorAuthentication,
)


class SessionState(str, Enum):

    IDLE = "idle"
    STARTING = "starting"
    CLOUD_LOGIN = "cloud_login"
    PORTAL_READY = "portal_ready"
    WINTHOR_LOGIN = "winthor_login"
    READY = "ready"
    RUNNING_ROUTINE = "running_routine"
    CLOSING = "closing"
    CLOSED = "closed"
    ERROR = "error"


class SessionManager:

    def __init__(self):
        self.controller = AppController()

        self.cloud = CloudAuthentication(
            dry_run=False
        )

        self.portal = PortalClient(
            dry_run=False
        )

        self.authentication = WinThorAuthentication(
            dry_run=False
        )

        self.winthor = None
        self.active_routine = None

        self.state = SessionState.IDLE
        self.session_pid = None
        self.started_at = None

    def set_state(self, state):
        previous = self.state
        self.state = state

        logger.info(
            f"Estado da sessão: "
            f"{previous.value} -> {state.value}"
        )

    def assert_session_process(self, pid):
        if pid != self.session_pid:
            raise RuntimeError(
                "A janela pertence a outra sessão"
            )

    def connect(self):
        if self.state == SessionState.READY:
            return self.winthor

        if self.state != SessionState.IDLE:
            raise RuntimeError(
                "Estado inválido para iniciar sessão"
            )

        if self.controller.is_running():
            raise RuntimeError(
                "Já existe um App Controller aberto. "
                "Encerre-o antes de iniciar o worker."
            )

        self.started_at = time.monotonic()

        try:
            self.set_state(SessionState.STARTING)

            self.controller.start()

            self.set_state(SessionState.CLOUD_LOGIN)

            cloud_portal = self.cloud.login()

            if cloud_portal is None:
                raise RuntimeError(
                    "Portal não retornado pela autenticação"
                )

            self.session_pid = cloud_portal.pid

            self.set_state(SessionState.PORTAL_READY)

            self.portal.attach()

            self.assert_session_process(
                self.portal.window.pid
            )

            self.portal.open_winthor()

            self.set_state(
                SessionState.WINTHOR_LOGIN
            )

            self.authentication.attach(timeout=90)

            self.assert_session_process(
                self.authentication.window.pid
            )

            self.winthor = (
                self.authentication.login()
            )

            if self.winthor is None:
                raise RuntimeError(
                    "Autenticação WinThor não concluída"
                )

            self.assert_session_process(
                self.winthor.window.pid
            )

            self.set_state(SessionState.READY)

            elapsed = (
                time.monotonic() - self.started_at
            )

            logger.success(
                f"Sessão pronta em {elapsed:.2f}s"
            )

            return self.winthor

        except Exception:
            self.set_state(SessionState.ERROR)
            raise

    def open_routine(self, routine_code):
        if self.state != SessionState.READY:
            raise RuntimeError(
                "Sessão não está disponível"
            )

        if self.active_routine is not None:
            raise RuntimeError(
                "Já existe uma rotina ativa"
            )

        code = str(routine_code)

        try:
            previous_handles = {
                window.handle
                for window in self.controller.get_windows()
            }

            self.set_state(
                SessionState.RUNNING_ROUTINE
            )

            self.winthor.open_routine(code)

            routine = (
                self.winthor.wait_for_routine_window(
                    previous_handles=previous_handles,
                    routine_code=code,
                    timeout=90,
                )
            )

            self.assert_session_process(
                routine.pid
            )

            self.active_routine = routine

            logger.success(
                f"Rotina disponível: {routine.title}"
            )

            return routine

        except Exception:
            self.set_state(SessionState.ERROR)
            raise

    def close_routine(self):
        if self.active_routine is None:
            raise RuntimeError(
                "Nenhuma rotina ativa"
            )

        if self.state != SessionState.RUNNING_ROUTINE:
            raise RuntimeError(
                "Estado inválido para fechar rotina"
            )

        try:
            self.winthor.close_routine(
                self.active_routine,
                timeout=30,
            )

            self.active_routine = None

            self.set_state(SessionState.READY)

        except Exception:
            self.set_state(SessionState.ERROR)
            raise

    def close_winthor(self, timeout=30):
        if self.winthor is None:
            raise RuntimeError(
                "WinThor não conectado"
            )

        if self.active_routine is not None:
            raise RuntimeError(
                "Existe uma rotina ativa"
            )

        handle = self.winthor.window.handle
        portal_handle = self.portal.window.handle

        other_windows = [
            window
            for window in self.controller.get_windows()
            if window.pid == self.session_pid
            and window.handle not in (
                handle,
                portal_handle,
            )
        ]

        if other_windows:
            raise RuntimeError(
                "Existem janelas adicionais abertas"
            )

        self.controller.focus(handle)

        self.winthor.ensure_main_screen()

        logger.info("Encerrando WinThor")

        self.winthor.input.hotkey("alt", "f4")

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            if not win32gui.IsWindow(handle):

                logger.success(
                    "Janela principal do WinThor encerrada"
                )

                self.winthor = None

                return

            time.sleep(0.5)

        raise TimeoutError(
            "WinThor não foi encerrado"
        )

    def disconnect(self):
        if self.state == SessionState.CLOSED:
            return

        if self.state != SessionState.READY:
            raise RuntimeError(
                "Sessão não está em estado seguro "
                "para desconexão"
            )

        if self.active_routine is not None:
            raise RuntimeError(
                "Existe uma rotina ativa"
            )

        try:
            self.set_state(SessionState.CLOSING)

            self.close_winthor()

            self.portal.attach()

            self.assert_session_process(
                self.portal.window.pid
            )

            self.portal.disconnect()

            if self.controller.is_running():
                raise RuntimeError(
                    "Ainda existem processos "
                    "App Controller ativos"
                )

            self.set_state(SessionState.CLOSED)

            logger.success(
                "Ciclo completo da sessão encerrado"
            )

        except Exception:
            self.set_state(SessionState.ERROR)
            raise
