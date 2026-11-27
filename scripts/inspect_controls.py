
from pywinauto import Desktop

from src.core.app_controller import AppController


def main():
    controller = AppController()
    windows = controller.get_windows()

    if not windows:
        print("Nenhuma janela encontrada.")
        return

    for info in windows:
        print("\n" + "=" * 70)
        print(f"JANELA: {info.title}")
        print(f"HANDLE: {info.handle}")

        for backend in ("win32", "uia"):
            print(f"\n=== BACKEND: {backend.upper()} ===")

            try:
                window = Desktop(
                    backend=backend
                ).window(handle=info.handle)

                window.print_control_identifiers(
                    depth=3
                )

            except Exception as error:
                print(f"Erro: {error}")


if __name__ == "__main__":
    main()
