
from loguru import logger

from src.core.app_controller import AppController


def main():
    logger.info("Iniciando WinThor Worker")

    controller = AppController()

    if not controller.is_running():
        logger.warning("App Controller não está aberto")
        return

    logger.success("App Controller está em execução")

    windows = controller.get_windows()

    logger.info(f"Janelas encontradas: {len(windows)}")

    for window in windows:
        print("-" * 60)
        print(f"PID: {window.pid}")
        print(f"Handle: {window.handle}")
        print(f"Título: {window.title}")
        print(f"Classe: {window.window_class}")


if __name__ == "__main__":
    main()
