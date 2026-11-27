
import argparse
import ctypes
from pathlib import Path

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

import cv2

from loguru import logger

from src.core.app_controller import AppController
from src.core.vision import VisionEngine
from src.core.instance_lock import InstanceLock


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--routine",
        required=True,
        choices=["506", "507", "552"],
    )

    args = parser.parse_args()
    code = args.routine

    with InstanceLock():

        controller = AppController()
        vision = VisionEngine()

        main_window = controller.get_winthor_window()

        candidates = [
            window
            for window in controller.get_windows(
                include_embedded=True
            )
            if window.pid == main_window.pid
            and window.title.startswith(f"{code} -")
        ]

        if not candidates:
            raise RuntimeError(
                f"Rotina {code} não encontrada"
            )

        controller.focus(main_window.handle)

        import win32gui
        import time

        time.sleep(0.5)

        if (
            win32gui.GetForegroundWindow()
            != main_window.handle
        ):
            raise RuntimeError(
                "Janela principal sem foco"
            )

        left, top, right, bottom = (
            win32gui.GetClientRect(
                main_window.handle
            )
        )

        left, top = win32gui.ClientToScreen(
            main_window.handle,
            (left, top),
        )

        right, bottom = win32gui.ClientToScreen(
            main_window.handle,
            (right, bottom),
        )

        region = (
            left,
            top,
            right - left,
            bottom - top,
        )

        template = f"routines/{code}/title.png"

        match = vision.find(
            template,
            region=region,
            confidence=0.90,
        )

        if match is not None:
            logger.info(
                f"Título candidato: {match.confidence:.2%}"
            )

            logger.info(
                f"Coordenadas: {match.center}"
            )

            image = vision.capture(
                (
                    match.x,
                    match.y,
                    match.width,
                    match.height,
                )
            )

        else:
            logger.warning(
                "A aparência do título incorporado difere "
                "do título da janela independente"
            )
            logger.info(
                "Selecione somente o texto do título da "
                f"rotina {code} e pressione ENTER"
            )

            # A seleção ocorre sobre uma captura estática.
            # Assim, nenhum clique é enviado ao ERP.
            screenshot = vision.capture(region)

            x, y, width, height = cv2.selectROI(
                f"Selecione o titulo da rotina {code}",
                screenshot,
                showCrosshair=True,
                fromCenter=False,
            )

            cv2.destroyAllWindows()

            if width <= 0 or height <= 0:
                raise RuntimeError(
                    "Seleção do título cancelada"
                )

            image = screenshot[
                y:y + height,
                x:x + width,
            ].copy()

            logger.info(
                "Título incorporado selecionado: "
                f"{width}x{height}"
            )

        # Confirmação visual feita sobre uma
        # imagem estática, sem clicar no ERP.
        preview = cv2.resize(
            image,
            None,
            fx=3,
            fy=3,
            interpolation=cv2.INTER_NEAREST,
        )

        cv2.imshow(
            "Confira o titulo - ENTER salva / ESC cancela",
            preview,
        )

        key = cv2.waitKey(0) & 0xFF

        cv2.destroyAllWindows()

        if key not in (10, 13):
            logger.warning("Criação cancelada")
            return

        destination = (
            Path("assets/templates/routines")
            / code
            / "title_embedded.png"
        )

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if not cv2.imwrite(
            str(destination),
            image,
        ):
            raise RuntimeError(
                "Falha ao salvar template"
            )

        logger.success(
            f"Template criado: {destination}"
        )


if __name__ == "__main__":
    main()
