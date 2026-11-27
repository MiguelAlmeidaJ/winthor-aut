
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import time

import win32gui
import win32process

from loguru import logger

from src.core.app_controller import AppController
from src.core.vision import VisionEngine


def main():
    controller = AppController()
    vision = VisionEngine()

    logger.info("Diagnóstico de foco do WinThor")
    logger.info("Retorne à tela de login interno")

    for remaining in range(5, 0, -1):
        print(f"Iniciando em {remaining}s...")
        time.sleep(1)

    deadline = time.monotonic() + 30

    while time.monotonic() < deadline:

        pids = {
            process.pid
            for process in controller.get_processes()
        }

        foreground = win32gui.GetForegroundWindow()

        if not foreground:
            time.sleep(1)
            continue

        _, pid = win32process.GetWindowThreadProcessId(
            foreground
        )

        title = controller.normalize_title(
            win32gui.GetWindowText(foreground)
        )

        window_class = win32gui.GetClassName(
            foreground
        )

        rect = win32gui.GetWindowRect(
            foreground
        )

        print("\n" + "=" * 60)
        print(f"Handle: {foreground}")
        print(f"PID: {pid}")
        print(f"PIDs AppController: {pids}")
        print(f"Título: {title}")
        print(f"Classe: {window_class}")
        print(f"Dimensões: {rect}")
        print(f"PID válido: {pid in pids}")

        match = vision.find(
            "winthor_login/login_screen.png",
            confidence=0.85,
        )

        if match:
            print("Template encontrado: SIM")
            print(f"Posição: {match.center}")
            print(f"Confiança: {match.confidence:.2%}")

            x, y = match.center

            point_handle = win32gui.WindowFromPoint(
                (x, y)
            )

            root_handle = win32gui.GetAncestor(
                point_handle,
                2,
            )

            _, point_pid = (
                win32process.GetWindowThreadProcessId(
                    point_handle
                )
            )

            print(f"Handle sob o template: {point_handle}")
            print(f"Handle raiz: {root_handle}")
            print(f"PID sob o template: {point_pid}")
            print(
                f"Pertence ao AppController: "
                f"{point_pid in pids}"
            )

        else:
            print("Template encontrado: NÃO")

        time.sleep(2)

    logger.success("Diagnóstico concluído")


if __name__ == "__main__":
    main()
