
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import win32gui

from pywinauto import Desktop
from src.core.app_controller import AppController


def main():
    controller = AppController()

    pids = {
        process.pid
        for process in controller.get_processes()
    }

    foreground = win32gui.GetForegroundWindow()

    print("=== DIAGNÓSTICO DE AUTENTICAÇÃO WINTHOR ===")
    print(f"Processos: {pids}")
    print(f"Janela em primeiro plano: {foreground}")

    for backend in ("win32", "uia"):

        print(f"\n=== BACKEND: {backend.upper()} ===")

        desktop = Desktop(backend=backend)

        for window in desktop.windows():

            try:
                pid = window.process_id()

                if pid not in pids:
                    continue

                rect = window.rectangle()

                raw_title = window.window_text()

                title = controller.normalize_title(
                    raw_title
                )

                print("-" * 60)
                print(f"PID: {pid}")
                print(f"Handle: {window.handle}")
                print(f"Título original: {raw_title!r}")
                print(f"Título normalizado: {title!r}")
                print(f"Classe: {window.class_name()}")
                print(f"Visível: {window.is_visible()}")
                print(f"Dimensões: {rect.width()}x{rect.height()}")
                print(f"Posição: {rect.left}, {rect.top}")

                print(
                    f"Primeiro plano: "
                    f"{window.handle == foreground}"
                )

            except Exception as error:
                print(f"Erro: {error}")


if __name__ == "__main__":
    main()
