
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import argparse
import time

from loguru import logger

from src.core.portal import PortalClient


def main():
    parser = argparse.ArgumentParser(
        description="Teste de abertura do WinThor"
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Permitir abertura real do WinThor",
    )

    args = parser.parse_args()

    logger.info(
        f"Modo: {'REAL' if args.execute else 'SIMULAÇÃO'}"
    )

    client = PortalClient(
        dry_run=not args.execute
    )

    client.attach()

    previous_handles = client.open_winthor()

    if not args.execute:
        logger.success("Simulação concluída")
        return

    deadline = time.monotonic() + 60
    detected = set()

    while time.monotonic() < deadline:

        for window in client.controller.get_windows():

            if window.pid != client.window.pid:
                continue

            if window.handle in previous_handles:
                continue

            identity = (
                window.handle,
                window.title,
            )

            if identity in detected:
                continue

            detected.add(identity)

            logger.info(
                f"Nova janela: {window.title}"
            )

            print(f"PID: {window.pid}")
            print(f"Handle: {window.handle}")
            print(f"Classe: {window.window_class}")

        time.sleep(0.5)

    if not detected:
        raise TimeoutError(
            "Nenhuma nova janela identificada"
        )

    logger.success(
        "Diagnóstico de abertura concluído"
    )


if __name__ == "__main__":
    main()
