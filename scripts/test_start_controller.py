
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import argparse
import time

from loguru import logger
from pywinauto import Desktop

from src.core.app_controller import AppController


def main():
    parser = argparse.ArgumentParser(
        description="Teste de inicialização do App Controller"
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Permitir abertura real do App Controller",
    )

    args = parser.parse_args()

    controller = AppController()

    logger.info("Teste de inicialização")
    logger.info(f"Executável: {controller.executable}")

    if not controller.executable.is_file():
        raise FileNotFoundError(
            "Executável não encontrado"
        )

    if controller.is_running():
        logger.warning(
            "App Controller já está em execução"
        )
        return

    if not args.execute:
        logger.info(
            "[DRY-RUN] App Controller seria iniciado"
        )
        return

    controller.start()

    deadline = time.monotonic() + 60
    desktop = Desktop(backend="win32")

    detected = set()

    while time.monotonic() < deadline:

        processes = controller.get_processes()
        pids = {process.pid for process in processes}

        for window in desktop.windows():

            try:
                if window.process_id() not in pids:
                    continue

                if not window.is_visible():
                    continue

                rect = window.rectangle()

                if rect.width() <= 0 or rect.height() <= 0:
                    continue

                title = controller.normalize_title(
                    window.window_text()
                )

                identity = (
                    window.handle,
                    title,
                )

                if identity in detected:
                    continue

                detected.add(identity)

                logger.success(
                    "Janela do App Controller detectada"
                )

                print("-" * 60)
                print(f"PID: {window.process_id()}")
                print(f"Handle: {window.handle}")
                print(f"Título: {title}")
                print(f"Classe: {window.class_name()}")
                print(f"Dimensões: {rect.width()}x{rect.height()}")

            except Exception as error:
                logger.debug(
                    f"Erro ao inspecionar janela: {error}"
                )

        time.sleep(0.5)

    if not detected:
        raise TimeoutError(
            "Nenhuma janela visível identificada"
        )

    logger.success(
        "Diagnóstico de inicialização concluído"
    )


if __name__ == "__main__":
    main()
