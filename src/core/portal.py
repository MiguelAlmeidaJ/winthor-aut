import win32gui

import psutil
import win32gui
import win32con
import win32process

from pywinauto import Desktop

import time

from loguru import logger

from src.core.app_controller import AppController
from src.core.authentication import CloudAuthentication
from src.core.vision import VisionEngine
from src.core.input_controller import InputController


class PortalClient:

    def __init__(self, dry_run=True):
        self.controller = AppController()
        self.vision = VisionEngine()

        self.authentication = CloudAuthentication()

        self.dry_run = dry_run
        self.window = None
        self.input = None

    def attach(self):
        windows = [
            window
            for window in self.controller.get_windows()
            if window.title.casefold().startswith(
                "totvs cloud - linha winthor -"
            )
        ]

        if len(windows) != 1:
            raise RuntimeError(
                "Portal TOTVS não identificado "
                "de forma inequívoca"
            )

        self.window = windows[0]

        self.controller.focus(
            self.window.handle
        )

        self.input = InputController(
            vision=self.vision,
            target_handle=self.window.handle,
            dry_run=self.dry_run,
        )

        time.sleep(0.5)

        self.input.assert_focus()

        logger.success("Portal TOTVS conectado")

        return self
    
    def normalize_icon_selection(self):
        self.input.assert_focus()

        region = self.get_region()

        left, top, width, height = region

        x = left + int(width * 0.50)
        y = top + int(height * 0.45)

        point_handle = win32gui.WindowFromPoint(
            (x, y)
        )

        root_handle = win32gui.GetAncestor(
            point_handle,
            2,
        )

        if root_handle != self.window.handle:
            raise RuntimeError(
                "Área de normalização pertence "
                "a outra janela"
            )

        if self.get_region() != region:
            raise RuntimeError(
                "Portal mudou de posição"
            )

        self.input.assert_focus()

        logger.info(
            "Normalizando seleção dos ícones"
        )

        self.input.click_at(x, y)

        if not self.dry_run:
            time.sleep(0.8)

        self.input.assert_focus()

    def get_region(self):
        if self.window is None:
            raise RuntimeError("Portal não conectado")

        return self.authentication.get_region(
            self.window.handle
        )
        
    
    def wait_for_disconnect_dialog(self, timeout=30):
        deadline = time.monotonic() + timeout
        desktop = Desktop(backend="win32")

        detected = set()

        logger.info(
            "Aguardando confirmação de desconexão"
        )

        while time.monotonic() < deadline:

            handles = set()

            # Prioriza a janela em primeiro plano.
            foreground = win32gui.GetForegroundWindow()

            if foreground:
                handles.add(foreground)

            # Complementa a busca com as demais janelas.
            def enum_callback(handle, _):
                handles.add(handle)
                return True

            win32gui.EnumWindows(
                enum_callback,
                None,
            )

            candidates = []

            for handle in handles:
                try:
                    if not win32gui.IsWindow(handle):
                        continue

                    _, pid = (
                        win32process.GetWindowThreadProcessId(
                            handle
                        )
                    )

                    if pid != self.window.pid:
                        continue

                    if not win32gui.IsWindowVisible(handle):
                        continue

                    if handle == self.window.handle:
                        continue

                    raw_title = win32gui.GetWindowText(
                        handle
                    )

                    title = self.controller.normalize_title(
                        raw_title
                    )

                    window_class = win32gui.GetClassName(
                        handle
                    )

                    identity = (handle, title)

                    if identity not in detected:
                        detected.add(identity)

                        logger.debug(
                            f"Janela detectada: {title!r} | "
                            f"Handle: {handle} | "
                            f"Classe: {window_class}"
                        )

                    if title.strip().casefold() != (
                        "janela do programa"
                    ):
                        continue

                    left, top, right, bottom = (
                        win32gui.GetWindowRect(handle)
                    )

                    if right <= left or bottom <= top:
                        continue

                    candidates.append(handle)

                except Exception as error:
                    logger.debug(
                        f"Falha ao inspecionar janela: {error}"
                    )

            if len(candidates) > 1:
                raise RuntimeError(
                    "Múltiplas janelas de confirmação"
                )

            if len(candidates) == 1:
                handle = candidates[0]

                logger.success(
                    f"Confirmação localizada: {handle}"
                )

                return desktop.window(
                    handle=handle
                ).wrapper_object()

            time.sleep(0.5)

        raise TimeoutError(
            "Confirmação de desconexão não localizada"
        )

        
    def disconnect(self, timeout=30):
        if self.window is None:
            raise RuntimeError("Portal não conectado")

        handle = self.window.handle
        pid = self.window.pid

        process = psutil.Process(pid)

        other_windows = [
            window
            for window in self.controller.get_windows()
            if window.pid == pid
            and window.handle != handle
        ]

        if other_windows:
            raise RuntimeError(
                "Existem outras janelas abertas na sessão"
            )

        self.input.assert_focus()

        if self.dry_run:
            logger.info("[DRY-RUN] Solicitar desconexão")
            logger.info("[DRY-RUN] Validar confirmação")
            logger.info("[DRY-RUN] Clicar em OK")
            return

        logger.info("Enviando WM_CLOSE ao portal")

        win32gui.PostMessage(
            handle,
            win32con.WM_CLOSE,
            0,
            0,
        )

        dialog = self.wait_for_disconnect_dialog()

        logger.success(
            "Janela de confirmação localizada"
        )

        dialog.set_focus()

        time.sleep(0.5)

        dialog_input = InputController(
            vision=self.vision,
            target_handle=dialog.handle,
            dry_run=False,
        )

        dialog_input.assert_focus()

        region = self.authentication.get_region(
            dialog.handle
        )

        self.vision.wait_for(
            "portal/disconnect_message.png",
            region=region,
            confidence=0.97,
            timeout=10,
        )

        logger.success(
            "Mensagem de desconexão validada"
        )

        button = self.vision.wait_for(
            "portal/btn_ok.png",
            region=region,
            confidence=0.97,
            timeout=10,
        )

        dialog_input.assert_focus()

        if self.authentication.get_region(
            dialog.handle
        ) != region:
            raise RuntimeError(
                "Janela de confirmação mudou de posição"
            )

        point_handle = win32gui.WindowFromPoint(
            button.center
        )

        root_handle = win32gui.GetAncestor(
            point_handle,
            2,
        )

        if root_handle != dialog.handle:
            raise RuntimeError(
                "Botão não pertence à janela de confirmação"
            )

        _, current_pid = (
            win32process.GetWindowThreadProcessId(
                dialog.handle
            )
        )

        if current_pid != pid:
            raise RuntimeError(
                "Processo de confirmação divergente"
            )

        logger.info("Confirmando desconexão")

        dialog_input.click_at(*button.center)

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            if not process.is_running():

                logger.success(
                    "App Controller encerrado com sucesso"
                )

                self.window = None
                self.input = None

                return

            time.sleep(0.5)

        raise TimeoutError(
            "Desconexão solicitada, mas o processo "
            "continua em execução"
        )

    def get_winthor_icon_region(self):
        left, top, width, height = self.get_region()

        if width < 1000 or height < 600:
            raise RuntimeError(
                "Portal precisa estar maximizado"
            )

        return (
            left + int(width * 0.385),
            top + int(height * 0.075),
            int(width * 0.06),
            int(height * 0.11),
        )


    def open_winthor(self):
        if self.window is None:
            raise RuntimeError("Portal não conectado")

        self.input.assert_focus()

        # Impede a abertura de uma segunda aplicação
        # ou a interação com uma sessão já ocupada.
        other_windows = [
            window
            for window in self.controller.get_windows()
            if window.pid == self.window.pid
            and window.handle != self.window.handle
        ]

        if other_windows:
            raise RuntimeError(
                "Existem outras janelas abertas na sessão"
            )

        previous_handles = {
            window.handle
            for window in self.controller.get_windows()
        }

        portal_region = self.get_region()

        # Verifica se já existe um formulário de login
        # renderizado sobre o portal.
        login_screen = self.vision.find(
            "winthor_login/login_screen.png",
            region=portal_region,
            confidence=0.97,
        )

        if login_screen is not None:
            raise RuntimeError(
                "Já existe um formulário de login aberto"
            )

        # Remove a seleção dos ícones.
        self.normalize_icon_selection()

        # Restringe a busca exclusivamente ao WinThor.
        icon_region = self.get_winthor_icon_region()

        logger.info(
            f"Região de reconhecimento: {icon_region}"
        )

        try:

            icon = self.wait_for_winthor_icon(
                region=icon_region,
                timeout=15,
            )

        except TimeoutError:

            logger.error(
                "Falha no reconhecimento do ícone WinThor"
            )

            if win32gui.GetForegroundWindow() == self.window.handle:

                self.vision.save_screenshot(
                    "portal_recognition_failure.png",
                    region=portal_region,
                )

                self.vision.save_screenshot(
                    "portal_icon_failure.png",
                    region=icon_region,
                )

            raise

        self.input.assert_focus()

        if self.get_region() != portal_region:
            raise RuntimeError(
                "A janela do portal mudou de posição"
            )

        x, y = icon.center

        point_handle = win32gui.WindowFromPoint(
            (x, y)
        )

        root_handle = win32gui.GetAncestor(
            point_handle,
            2,
        )

        if root_handle != self.window.handle:
            raise RuntimeError(
                "Ícone pertence a outra janela"
            )

        _, current_pid = (
            win32process.GetWindowThreadProcessId(
                point_handle
            )
        )

        if current_pid != self.window.pid:
            raise RuntimeError(
                "Processo proprietário divergente"
            )

        self.input.assert_focus()

        logger.success(
            "Ícone do WinThor validado"
        )

        logger.debug(
            f"Coordenadas: ({x}, {y}) | "
            f"Confiança: {icon.confidence:.2%}"
        )

        self.input.click_at(
            x,
            y,
            clicks=2,
        )

        if self.dry_run:
            logger.success(
                "[DRY-RUN] Abertura do WinThor simulada"
            )

            return previous_handles

        logger.success(
            "Solicitação de abertura do WinThor enviada"
        )

        return previous_handles


    def wait_for_winthor_icon(
        self,
        region,
        timeout=15,
    ):

        expected_portal_region = (
            0, 0, 1920, 1030
        )

        expected_icon_region = (
            739, 77, 115, 113
        )

        if self.get_region() != expected_portal_region:
            raise RuntimeError(
                "Resolução do portal não homologada"
            )

        if region != expected_icon_region:
            raise RuntimeError(
                "Região do ícone não homologada"
            )

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            self.input.assert_focus()

            if self.get_region() != expected_portal_region:
                raise RuntimeError(
                    "Região do portal alterada"
                )

            if self.get_winthor_icon_region() != region:
                raise RuntimeError(
                    "Região de reconhecimento alterada"
                )

            symbol = self.vision.find(
                "portal/symbol_winthor.png",
                region=region,
                confidence=0.98,
            )

            if symbol is None:
                time.sleep(0.5)
                continue

            labels = []

            for template in (
                "portal/label_winthor.png",
                "portal/label_winthor_focused.png",
            ):

                match = self.vision.find(
                    template,
                    region=region,
                    confidence=0.95,
                )

                if match is not None:
                    labels.append(
                        (template, match)
                    )

            if not labels:
                time.sleep(0.5)
                continue

            sx, sy = symbol.center

            left, top, width, height = region

            relative_x = sx - left
            relative_y = sy - top

            if not (
                57 <= relative_x <= 69
                and 35 <= relative_y <= 47
            ):
                logger.warning(
                    "Posição do símbolo inválida"
                )

                time.sleep(0.5)
                continue

            # Prioriza os templates de maior confiança.
            labels.sort(
                key=lambda item: item[1].confidence,
                reverse=True,
            )

            for template, label in labels:

                lx, ly = label.center

                horizontal = abs(sx - lx)
                vertical = ly - sy

                if horizontal > 6:
                    continue

                if not 30 <= vertical <= 38:
                    continue

                self.input.assert_focus()

                if self.get_region() != expected_portal_region:
                    raise RuntimeError(
                        "Portal mudou de posição"
                    )

                logger.success(
                    "Reconhecimento visual e "
                    "geométrico validado"
                )

                logger.info(
                    f"Símbolo: "
                    f"{symbol.confidence:.2%}"
                )

                logger.info(
                    f"Texto: "
                    f"{label.confidence:.2%}"
                )

                logger.info(
                    f"Template utilizado: {template}"
                )

                logger.debug(
                    f"Alinhamento: {horizontal}px | "
                    f"Distância: {vertical}px"
                )

                logger.debug(
                    f"Posição relativa: "
                    f"({relative_x}, {relative_y})"
                )

                return symbol

            time.sleep(0.5)

        raise TimeoutError(
            "Não foi possível validar o símbolo "
            "e o texto do WinThor"
        )


    def wait_for_new_window(
        self,
        previous_handles,
        timeout=60,
    ):
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            for window in self.controller.get_windows():

                if window.pid != self.window.pid:
                    continue

                if window.handle in previous_handles:
                    continue

                logger.success(
                    f"Nova janela detectada: {window.title}"
                )

                return window

            time.sleep(0.5)

        raise TimeoutError(
            "Nenhuma nova janela identificada "
            "após abrir o WinThor"
        )
