
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    pass

from pathlib import Path

import cv2
import pyautogui
import win32gui

from loguru import logger
from src.core.portal import PortalClient


def main():
    portal = PortalClient(dry_run=True)
    portal.attach()

    region = portal.get_region()

    portal.input.assert_focus()

    logger.info(f"Resolução: {pyautogui.size()}")
    logger.info(f"Região: {region}")
    logger.info(f"Handle: {portal.window.handle}")

    screenshot = pyautogui.screenshot(
        region=region
    )

    import numpy as np

    frame = cv2.cvtColor(
        np.array(screenshot),
        cv2.COLOR_RGB2BGR,
    )

    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY,
    )

    output = Path("storage/screenshots")
    output.mkdir(parents=True, exist_ok=True)

    cv2.imwrite(
        str(output / "portal_current.png"),
        frame,
    )

    templates = (
        "icon_winthor.png",
        "icon_winthor_normal.png",
    )

    annotated = frame.copy()

    for name in templates:

        path = (
            Path("assets/templates/portal") / name
        )

        template = cv2.imread(
            str(path),
            cv2.IMREAD_GRAYSCALE,
        )

        if template is None:
            logger.error(f"Template inválido: {name}")
            continue

        height, width = template.shape

        logger.info(
            f"Template: {name} | "
            f"Dimensões: {width}x{height}"
        )

        if (
            height > gray.shape[0]
            or width > gray.shape[1]
        ):
            continue

        result = cv2.matchTemplate(
            gray,
            template,
            cv2.TM_CCOEFF_NORMED,
        )

        _, confidence, _, location = (
            cv2.minMaxLoc(result)
        )

        x, y = location

        center = (
            region[0] + x + width // 2,
            region[1] + y + height // 2,
        )

        logger.info(
            f"Confiança: {confidence:.2%}"
        )

        logger.info(f"Centro: {center}")

        handle = win32gui.WindowFromPoint(center)

        logger.info(
            f"Handle sob o resultado: {handle}"
        )

        crop = frame[
            y:y + height,
            x:x + width,
        ]

        cv2.imwrite(
            str(output / f"match_{name}"),
            crop,
        )

        cv2.rectangle(
            annotated,
            (x, y),
            (x + width, y + height),
            (0, 0, 255),
            2,
        )

        cv2.putText(
            annotated,
            f"{confidence:.2%}",
            (x, y + height + 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 0, 255),
            1,
        )

    cv2.imwrite(
        str(output / "portal_diagnostic.png"),
        annotated,
    )

    logger.success("Diagnóstico concluído")


if __name__ == "__main__":
    main()
